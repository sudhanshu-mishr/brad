"""Run real local benchmarks with no network or model downloads."""
import argparse,json,sys
from hardware import device_info
from performance import benchmark
from brad import MODEL
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",default=MODEL);p.add_argument("--runs",type=int,default=2)
    p.add_argument("--cold",action="store_true",help="Explicitly unload selected model before run")
    a=p.parse_args()
    try:print(json.dumps({"device":device_info(),**benchmark(a.model,a.runs,a.cold)},indent=2))
    except Exception as e:print("Benchmark failed:",e,file=sys.stderr);return 1
    return 0
if __name__=="__main__":sys.exit(main())
