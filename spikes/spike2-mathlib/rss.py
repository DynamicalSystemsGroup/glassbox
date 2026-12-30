import resource, subprocess, sys, time
t=time.time(); p=subprocess.run(sys.argv[1:], stdin=subprocess.DEVNULL, capture_output=True, text=True)
print(p.stdout[-3000:], p.stderr[-3000:])
print(f"exit={p.returncode} wall={time.time()-t:.1f}s peak_rss={resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024:.0f}MB")
