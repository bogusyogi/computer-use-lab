-- Receiver for one save route, loaded inside a private Neovim. It checks a whole driver record and writes in one
-- synchronous turn of the editor's main loop, so nothing inside this editor can run between the check and the write.
-- The host binds. The driver gets its own socket (CU_SOCKET) that answers look, save, settle and verify and nothing else.
-- Neovim's RPC server, which can run anything, stays with the host. The device is never told its path.
local A,uv,fn=vim.api,vim.uv,vim.fn
local cmd,buf_call,autocmds=vim.cmd,A.nvim_buf_call,A.nvim_get_autocmds   -- Taken before any other code can replace them.
local skip={}   -- Negative controls only. Names the guards to leave out.
for k in (vim.env.CU_SKIP or ''):gmatch('%a+') do skip[k]=true end
local instance=fn.sha256(uv.hrtime()..':'..uv.os_getpid()..':'..tostring({})):sub(1,16)
local lives,done,cancelled,begun={}, {}, {}, {}
local HOOKS={'BufWrite','BufWritePre','BufWritePost','BufWriteCmd','FileWritePre','FileWritePost','FileWriteCmd','FileAppendPre','FileAppendPost','FileAppendCmd',
  'BufModifiedSet','OptionSet','FileChangedShell','FileChangedShellPost','FileChangedRO'}
local OPTIONS={'fileencoding','fileformat','bomb','binary','endofline','fixendofline','readonly','modifiable','buftype'}
local function digest(p)
  -- Opening a pipe or a device would hang or exhaust the editor. Only a bounded regular file is read.
  local s=uv.fs_stat(p)
  if not s or s.type~='file' or s.size>64*1024*1024 then return nil end
  local f=io.open(p,'rb')
  if not f then return nil end
  local s=f:read('*a')
  f:close()
  return fn.sha256(s)
end
local function identity(p)
  local s=uv.fs_lstat(p)
  if not s then return nil end
  return {type=s.type,dev=s.dev,inode=s.ino,links=s.nlink,mode=s.mode,size=s.size,mtime={s.mtime.sec,s.mtime.nsec},real=uv.fs_realpath(p)}
end
local function draft(b)return table.concat(A.nvim_buf_get_lines(b,0,-1,true),'\n')..'\n' end
local function options(b)
  local r={}
  for _,o in ipairs(OPTIONS) do r[o]=vim.bo[b][o] end
  r.backup,r.writebackup,r.patchmode,r.undofile=vim.o.backup,vim.o.writebackup,vim.o.patchmode,vim.bo[b].undofile
  return r
end
-- A buffer number is reused by :edit and a name survives close and reopen, so each load gets its own lifetime.
local function lifetime(b)
  if not lives[b] then
    local id=instance..':'..b..':'..uv.hrtime()
    lives[b]=id
    A.nvim_buf_attach(b,false,{on_detach=function()if lives[b]==id then lives[b]=nil end end,on_reload=function()if lives[b]==id then lives[b]=nil end end})
  end
  return lives[b]
end
local function hooks(b)
  local r={}
  for _,a in ipairs(autocmds({event=HOOKS})) do
    if not a.buffer or a.buffer==0 or a.buflocal~=true or a.buffer==b then r[#r+1]=a.event..':'..(a.group_name or '')..':'..(a.pattern or '') end
  end
  table.sort(r)
  return r
end
local function others(b)
  local r={}
  for _,x in ipairs(A.nvim_list_bufs()) do
    if x~=b and A.nvim_buf_is_loaded(x) then
      local p=A.nvim_buf_get_name(x)
      r[#r+1]={buffer=x,tick=A.nvim_buf_get_changedtick(x),modified=vim.bo[x].modified,name=p,draft=fn.sha256(draft(x)),disk=digest(p)}
    end
  end
  return r
end
local function focus()return {buffer=A.nvim_get_current_buf(),window=A.nvim_get_current_win(),tab=A.nvim_get_current_tabpage(),cursor=A.nvim_win_get_cursor(0),
  registers={fn.getreg('"'),fn.getreg('0'),fn.getreg('/')}} end
local function same(a,b)return vim.deep_equal(a,b) end
-- Host only. Captures everything the later write depends on.
local function bind(b)
  local p=A.nvim_buf_get_name(b)
  return {record_version=1,route='neovim.write',recipient={instance=instance,buffer=b,lifetime=lifetime(b),selection='explicit_buffer'},
    revision={tick=A.nvim_buf_get_changedtick(b),draft=fn.sha256(draft(b))},destination={path=p,identity=identity(p),before=digest(p)},
    serialization={options=options(b),bytes=fn.sha256(draft(b))},hooks={allowed=hooks(b)},
    exclusivity={editor='single_turn',filesystem='checked_not_locked'},evidence={'receiver_record','disk_digest','sibling_state'},
    invalidation={'lifetime','revision','path','destination','format','hooks'}}
end
local function check(r)
  local function on(k)return not skip[k] end
  if r.recipient.instance~=instance then return 'instance' end
  local b=r.recipient.buffer
  if not A.nvim_buf_is_valid(b) or not A.nvim_buf_is_loaded(b) then return 'lifetime' end
  if on('lifetime') and lives[b]~=r.recipient.lifetime then return 'lifetime' end
  -- A NUL cannot go through the digest function, and is not a qualified form of text file.
  if on('format') then for _,l in ipairs(A.nvim_buf_get_lines(b,0,-1,true)) do if l:find('\0',1,true) then return 'format' end end end
  if on('revision') and (A.nvim_buf_get_changedtick(b)~=r.revision.tick or fn.sha256(draft(b))~=r.revision.draft) then return 'revision' end
  if on('path') and A.nvim_buf_get_name(b)~=r.destination.path then return 'path' end
  if on('format') and not same(options(b),r.serialization.options) then return 'format' end
  local o=options(b)
  -- The expected bytes are only defined for this plain form.
  if on('format') and (o.bomb or o.binary or o.readonly or o.buftype~='' or not o.endofline or o.fileformat~='unix' or (o.fileencoding~='' and o.fileencoding~='utf-8')
    or o.backup or o.writebackup or o.undofile or o.patchmode~='') then return 'format' end
  if on('hooks') and (#r.hooks.allowed>0 or #hooks(b)>0) then return 'hooks' end
  local m=A.nvim_get_mode().mode
  if m:sub(1,1)=='r' or m:sub(1,1)=='c' then return 'modal' end   -- A prompt is waiting. Saving inside it is not qualified.
  local now=identity(A.nvim_buf_get_name(b))
  if on('destination') and (not now or now.type~='file' or now.links~=1 or not same(now,r.destination.identity) or digest(r.destination.path)~=r.destination.before) then return 'destination' end
end
local function applied(r)
  local b=r.recipient.buffer
  return A.nvim_buf_is_loaded(b) and lives[b]==r.recipient.lifetime and not vim.bo[b].modified and fn.sha256(draft(b))==r.revision.draft and digest(r.destination.path)==r.serialization.bytes
end
local CU={}
function CU.look(r)
  if r.recipient.instance==instance and applied(r) then return {state='bound',saved=true} end
  local why=check(r)
  if why then return {state='held',why=why} end
  return {state='bound',saved=false}
end
function CU.save(op,r,deadline)
  if done[op] then return {state='applied',record=done[op]} end
  if cancelled[op] then return {state='never'} end
  if begun[op] then return {state='unverified'} end
  -- Microseconds of the monotonic clock. A request that waited behind a prompt must not act after its caller gave up.
  if not skip.deadline and uv.hrtime()/1000>deadline then cancelled[op]=true;return {state='never',why='expired'} end
  local why=check(r)
  if why then return {state='refused',why=why} end
  local b=r.recipient.buffer
  local near,where=others(b),focus()
  -- The checks above read whole files. Ask again, so a slow check cannot carry the save past the deadline.
  if not skip.deadline and uv.hrtime()/1000>deadline then cancelled[op]=true;return {state='never',why='expired'} end
  begun[op]=true   -- From here silence is not proof of absence.
  -- The bang keeps Neovim from stopping to ask whether a file with a new time stamp may be overwritten. Everything it would
  -- ask about was compared with the record a few lines above, in this same turn.
  local ok=pcall(buf_call,b,function()cmd('silent write!')end)
  local bytes=digest(r.destination.path)
  if not ok or bytes~=r.serialization.bytes or vim.bo[b].modified or not same(near,others(b)) then return {state='unverified'} end
  done[op]={before=r.destination.before,after=bytes,path=r.destination.path,identity=identity(r.destination.path),siblings_unchanged=true,focus_unchanged=same(where,focus())}
  return {state='applied',record=done[op]}
end
function CU.settle(op,cancel,life)
  if life~=instance then return {state='lost'} end
  if done[op] then return {state='applied',record=done[op]} end
  if begun[op] then return {state='unverified'} end
  cancelled[op]=true
  return {state='never'}
end
function CU.verify(r)return {match=digest(r.destination.path)==r.serialization.bytes} end
local ARITY={look=1,save=3,settle=3,verify=1}
local function answer(line)
  local ok,q=pcall(vim.json.decode,line)
  if not ok or type(q)~='table' or type(q.call)~='string' or type(q.args)~='table' then return {error='malformed'} end
  local n=rawget(ARITY,q.call)
  if not n or #q.args~=n then return {error='unknown_call'} end
  local good,r=pcall(CU[q.call],unpack(q.args))
  return good and r or {error='failed'}
end
if vim.env.CU_SOCKET then
  local server=uv.new_pipe(false)
  assert(server:bind(vim.env.CU_SOCKET))
  assert(uv.fs_chmod(vim.env.CU_SOCKET,384))
  server:listen(8,function()
    local c,buffer=uv.new_pipe(false),''
    server:accept(c)
    c:read_start(function(err,data)
      if err or not data or #buffer+#data>65536 then return c:close() end
      buffer=buffer..data
      local line=buffer:match('^(.-)\n')
      if not line then return end
      c:read_stop()
      -- Editor state is only safe to touch on the main loop. One request for each connection.
      vim.schedule(function()c:write(vim.json.encode(answer(line))..'\n',function()c:close()end)end)
    end)
  end)
end
_G.CU_HOST={bind=function(b)return vim.json.encode(bind(b))end}   -- The lab host uses this over its own connection. A real device would keep it off this socket.
