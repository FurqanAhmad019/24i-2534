"""Rebuilds all three versions in the right order: original brief -> correction only -> revised (memo). Run: python run_all.py"""
import subprocess, sys, os
for mode in ('original', 'corrected100', 'revised'):
    print(f'=== MODE={mode} ==='); r = subprocess.run([sys.executable, 'pipeline.py'], env={**os.environ, 'MODE': mode}, capture_output=True, text=True)
    if r.returncode: print(r.stdout[-2000:], r.stderr[-3000:]); sys.exit(r.returncode)
print('done: output/ (submission), output_original/, output_corrected100/')
