"""Run one verification member in its own copy of the tutorial.
Usage: python3 run_one.py COPY_DIR STUDY MEMBER CORES"""
import importlib.util, json, sys
from pathlib import Path
copy, study, name, cores = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4])
drv = copy / "verification/scripts/mok_lid_driven_cavity_verification.py"
spec = importlib.util.spec_from_file_location("mokv", drv); m = importlib.util.module_from_spec(spec)
sys.modules["mokv"] = m; spec.loader.exec_module(m)
cfg = json.loads(m.REFERENCE_FILE.read_text())
if name == "mesh128":
    member = {"name": "mesh128", "nx": 128, "solid_ny": 8, "delta_t": 0.025, "solid": "highOrder"}
else:
    member = [x for x in cfg["studies"][study]["members"] if x["name"] == name][0]
row = m.run_member(study, member, float(cfg["end_time_s"]), cores, False)
print(name, row["fsi_iterations_mean"], row["fsi_iterations_max"], row["clock_time_s"])
