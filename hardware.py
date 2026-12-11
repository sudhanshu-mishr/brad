"""Conservative, offline hardware detection. Recommendations are not benchmarks."""
import os,platform,subprocess,shutil
from pathlib import Path

GIB=1024**3
PROFILES={
    "light":{"model":"qwen2.5:0.5b","download_mb":398,"ram_gib":4},
    "fast":{"model":"qwen2.5:1.5b","download_mb":986,"ram_gib":6},
    "balanced":{"model":"gemma3:4b","download_mb":3400,"ram_gib":12},
    "advanced":{"model":"gemma3:12b","download_mb":8200,"ram_gib":24},
}
VISION_MODEL="gemma3:4b"

def total_ram():
    try:
        if platform.system()=="Windows":
            import ctypes
            class Memory(ctypes.Structure):
                _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ("total","available","page_total","page_available","virtual_total","virtual_available","extended")]
            m=Memory();m.length=ctypes.sizeof(m)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):return m.total
        elif platform.system()=="Darwin":
            return int(subprocess.check_output(["/usr/sbin/sysctl","-n","hw.memsize"],timeout=3))
        else:
            return os.sysconf("SC_PHYS_PAGES")*os.sysconf("SC_PAGE_SIZE")
    except (OSError,ValueError,AttributeError,subprocess.SubprocessError):pass
    return 0

def recommend(ram):
    if ram>=24*GIB:return "advanced"
    if ram>=12*GIB:return "balanced"
    if ram>=6*GIB:return "fast"
    return "light"

def device_info():
    ram=total_ram()
    return {"os":platform.system(),"architecture":platform.machine(),"threads":os.cpu_count() or 1,
            "ram_gib":round(ram/GIB,1),"recommended":recommend(ram),"free_gib":round(shutil.disk_usage(Path.home()).free/GIB,1),
            "gpu":"Not probed; Ollama selects supported acceleration"}
