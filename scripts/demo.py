"""Run the real CLI and save a transcript used in the demonstration video."""
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    commands=[
        ['schedule','--tasks','data/sample.tsv','--out','results/demo_sample.tsv'],
        ['verify','--tasks','data/sample.tsv','--result','results/demo_sample.tsv'],
        ['schedule','--tasks','data/greedy_counterexample.tsv','--algorithm','greedy','--out','results/demo_greedy.tsv'],
        ['schedule','--tasks','data/greedy_counterexample.tsv','--out','results/demo_optimal.tsv'],
        ['schedule','--tasks','data/stress_100k/tasks.tsv','--out','results/demo_stress.tsv'],
        ['verify','--tasks','data/stress_100k/tasks.tsv','--result','results/demo_stress.tsv'],
    ]
    scenes=[]
    for command in commands:
        run=subprocess.run([sys.executable,'main.py']+command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
        if run.returncode: raise RuntimeError(run.stderr)
        scene=dict(command='python main.py '+' '.join(command),stdout=run.stdout.strip(),exit_code=run.returncode)
        scenes.append(scene)
        print('$ '+scene['command']+'\n'+scene['stdout'])
    (ROOT/'results/demo_transcript.json').write_text(json.dumps(scenes,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__ == '__main__': main()
