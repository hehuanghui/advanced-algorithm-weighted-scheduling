@echo off
setlocal
pushd "%~dp0"
set "pyexe=.venv\Scripts\python.exe"
if not exist "%pyexe%" set "pyexe=python"
set "src=data\greedy_counterexample.tsv"
if "%~1"=="1" goto input
if "%~1"=="2" goto greedy
if "%~1"=="3" goto dp
if "%~1"=="4" goto stress
echo Usage: demo.cmd 1 (input), 2 (greedy), 3 (DP), 4 (100k and verify)
goto done
:input
"%pyexe%" --version
echo Input: %src%
type "%src%"
goto done
:greedy
set "algo=greedy"
goto solve
:dp
set "algo=dp"
:solve
echo Running main.py schedule --algorithm %algo% --tasks %src%
"%pyexe%" main.py schedule --algorithm %algo% --tasks "%src%" --out "results\record_%algo%.tsv" || goto fail
type "results\record_%algo%.tsv"
goto done
:stress
echo Running main.py schedule on stress_100k
"%pyexe%" main.py schedule --tasks data/stress_100k/tasks.tsv --out results/record_100k.tsv || goto fail
echo Running main.py verify on the saved result
"%pyexe%" main.py verify --tasks data/stress_100k/tasks.tsv --result results/record_100k.tsv || goto fail
:done
popd
exit /b 0
:fail
popd
exit /b 1
