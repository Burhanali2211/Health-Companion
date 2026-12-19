"""Run with: python -m unittest discover -s assistant -t ."""
import os
import tempfile

os.environ["CHILLAI_MIC"] = "1"  # the same result on a machine with no microphone
os.environ["CHILLAI_SILENT"] = "1"  # no music or beeps while testing
# never read or change the real person's settings while testing
os.environ["CHILLAI_PROFILE"] = os.path.join(tempfile.mkdtemp(), "profile.json")
