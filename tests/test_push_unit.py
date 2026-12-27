"""The notification sender (tools/push/worker.mjs), with a made-up database and a made-up Firebase (1.32.1-ah45). See push_unit.mjs."""
import pathlib,subprocess,sys
sys.exit(subprocess.call(['node',str(pathlib.Path(__file__).resolve().parent/'push_unit.mjs')]))
