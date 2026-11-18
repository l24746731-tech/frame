from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\build_v3_hyperlapse.py")
s=p.read_text(encoding="utf-8")
s=s.replace("deshake=rx=12:ry=12:blocksize=8","deshake=rx=16:ry=16:blocksize=8")
p.write_text(s,encoding="utf-8")
print("Fixed deshake search radius to multiples of 16.")
