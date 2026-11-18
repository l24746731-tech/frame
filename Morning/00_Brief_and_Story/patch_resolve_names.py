from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\build_morning_resolve_projects.py")
s=p.read_text(encoding="utf-8")
s=s.replace('name=f"Morning_V2_{group}_20261117"','name=f"_mcp_morning_v2_{group.lower()}_20261117"')
p.write_text(s,encoding="utf-8")
print("Resolve project names now use the MCP-required _mcp_ prefix.")
