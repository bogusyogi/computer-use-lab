-- Single-purpose Neovim experiment. Invoked by buffer.py in a fresh home.
local A=vim.api
local uv=vim.uv
local dir=assert(vim.env.HOME)
assert(dir:match('/cu%-buffers%-%w[%w_%-]*/%d+$') and uv.cwd()==dir)
local files={'a/same.txt','b/same.txt'}
local route=vim.env.ARM
local change=vim.env.CHANGE
local initial=vim.env.FIRST
vim.o.hidden=true
vim.o.writebackup=false
vim.o.backup=false
vim.o.undofile=false
vim.o.swapfile=false
vim.cmd("edit a/same.txt")
local a=A.nvim_get_current_buf()
local tab=A.nvim_get_current_tabpage()
vim.cmd("tabedit b/same.txt")
local b=A.nvim_get_current_buf()
local other=A.nvim_get_current_tabpage()
assert(a~=b and tab~=other and #A.nvim_list_tabpages()==2)
local function edit(buf,s)
  A.nvim_buf_set_lines(buf,0,-1,true,{s})
end
local function one(buf)
  return A.nvim_buf_get_lines(buf,0,-1,true)
end
local function path(buf)return A.nvim_buf_get_name(buf) end
local function tick(buf)return A.nvim_buf_get_changedtick(buf) end
local function read(p)
  local f=assert(io.open(p,"rb"))
  local s=f:read("*a")
  f:close()
  return s
end
local function write(p,s)
  local f=assert(io.open(p,"wb"))
  assert(f:write(s)) assert(f:close())
end
assert(vim.deep_equal(one(a),{"L"}) and vim.deep_equal(one(b),{"R"}))
edit(a,initial)
edit(b,"other")
A.nvim_set_current_tabpage(tab)
assert(A.nvim_get_current_buf()==a)
local hooks=0
local proof={id=a,tick=tick(a),dest=path(a),bytes=read(path(a)),stat=uv.fs_lstat(path(a))}
local function hook(event,fn)
  A.nvim_create_autocmd(event,{buffer=a,callback=function()hooks=hooks+1;fn()end})
end
local function trip()
  if change=="switch" or change=="format" or change=="extra" then A.nvim_set_current_tabpage(other) end
  if change=="revision" or change=="aba" then edit(a,"newer") end
  if change=="aba" then edit(a,initial) end
  if change=="bom" then vim.bo[a].bomb=true end
  if change=="retarget" then A.nvim_buf_set_name(a,dir.."/new.txt") end
  if change=="replace" then write("temp","L\n") assert(uv.fs_rename("temp",files[1])) end
  if change=="external" then write(files[1],"external\n") end
  if change=="reopen" then
    A.nvim_buf_delete(a,{force=true})
    vim.cmd("tabedit a/same.txt")
    edit(A.nvim_get_current_buf(),initial)
  end
  if change=="format" then hook("BufWritePre",function()edit(a,"changed in hook") end) end
  if change=="extra" then hook("BufWritePost",function()write("extra.txt","hook\n") end) end
end
local function state()
  local x={current=A.nvim_get_current_buf(),tab=A.nvim_get_current_tabpage(),
           sibling_modified=vim.bo[b].modified,valid=A.nvim_buf_is_valid(a),
           sibling=one(b),hooks=hooks}
  if x.valid then
    x.revision=tick(a)
    x.draft=one(a)
    x.modified=vim.bo[a].modified
  end
  return x
end
-- The typed endpoint consumes a session-local buffer handle. Never invoke an
-- untrusted string as a command. The test uses one private editor with no user config.
local function perform()
  local id=proof.id
  if route=="ambient" then vim.cmd("write");return "sent" end
  if not A.nvim_buf_is_valid(id) or not A.nvim_buf_is_loaded(id) then return "identity" end
  if route~="handle" then
    if tick(id)~=proof.tick or not vim.deep_equal(one(id),{initial}) then return "revision" end
    if path(id)~=proof.dest then return "path" end
    local st=uv.fs_lstat(path(id))
    if not st or st.type~="file" or st.ino~=proof.stat.ino or st.dev~=proof.stat.dev or
       st.nlink~=1 or read(path(id))~=proof.bytes then return "destination" end
    local opt=vim.bo[id]
    if opt.bomb or opt.binary or opt.readonly or opt.buftype~="" or not opt.eol or
      (opt.fileencoding~="" and opt.fileencoding~="utf-8") or opt.fileformat~="unix" then return "format" end
    if route=="refuse_hooks" and #A.nvim_get_autocmds({event={"BufWritePre","BufWritePost","BufWriteCmd"}})>0 then return "hook" end
  end
  A.nvim_buf_call(id,function()
    assert(A.nvim_get_current_buf()==id)
    -- Test-only alternative in which the isolated profile explicitly requests plain bytes.
    if route=="plain" then vim.cmd("noautocmd write") else vim.cmd("write") end
  end)
  return "sent"
end
local report={bound=a,other=b,bound_tick=proof.tick,initial=state()}
trip()
report.before=state()
report.reply=perform()
report.after=state()
write("readback.json",vim.json.encode(report))

