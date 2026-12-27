"""Third-party Python MCP client against the disposable desktop worker."""
import asyncio,json,importlib.metadata
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
async def run():
    exe=Path(__file__).resolve().parents[1]/'native/run.py'
    conf=StdioServerParameters(command='/usr/bin/python3',args=['-B',str(exe),'--tools'])
    async with stdio_client(conf) as (reader,writer):
        async with ClientSession(reader,writer) as client:
            init=await client.initialize()
            tools=(await client.list_tools()).tools
            rows=[]
            async def invoke(name,**kw):
                reply=await client.call_tool(name,{'target':'scratch',**kw})
                output=json.loads(reply.content[0].text)
                rows.append(dict(name=name,arguments=kw,error=reply.isError,output=output))
                return output
            for t in tools:
                if t.name.endswith('.set'):
                    reader_name=t.name[:-3]+'read'
                    base=(await invoke(reader_name))['value']
                    assert (await invoke(t.name,value=not base))['value']!=base
                    assert (await invoke(t.name,value=base))['value']==base
            assert (await invoke('lab.window.file.save'))['disk_matches']
            assert (await invoke('lab.window.file.save'))['reason']=='spent'
            assert rows[-1]['error'] and not any(r['error'] for r in rows[:-1])
            Path('sdk.json').write_text(json.dumps(dict(version=importlib.metadata.version('mcp'),
                protocol=init.protocolVersion,names=[t.name for t in tools],calls=rows),indent=2))
if __name__=='__main__': asyncio.run(run())

