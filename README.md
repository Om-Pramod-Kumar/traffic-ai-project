# Adaptive Traffic Signal Control with Emergency Vehicle Preemption

Adaptive traffic signal control and emergency-vehicle preemption for a four-arm, three-lane, left-hand junction, built with Python, the SUMO traffic simulator and YOLO-based vehicle detection.

The project compares a fixed-timer signal against a demand-based adaptive controller, adds a safe preemption controller that gives green to an approaching ambulance, and includes two vision components: a vehicle counter that turns traffic footage into simulator demand, and an emergency-vehicle detector.

## Features

- **Junction model.** Four arms, three lanes per approach (left, straight, right), left-hand traffic, four signal phases with fixed yellow and all-red intervals. Free left turns are green in every phase.
- **Three controllers.**
  - *Fixed timer*: the baseline.
  - *Adaptive*: green time set from the number of waiting vehicles, within minimum and maximum limits; empty right-turn phases are skipped.
  - *Adaptive + preemption*: a state machine that waits for the minimum green, runs yellow and all-red, gives green to the closest approaching ambulance, then resumes.
- **Vehicle counting.** YOLOv8 with ByteTrack counts vehicles crossing a line in video, and the counts are converted into scaled per-arm demand for the simulator.
- **Emergency-vehicle detector.** A YOLOv8n model fine-tuned for ambulances and fire trucks (lights on and off), trained with hard-negative background frames to reduce false alarms. It runs on video as a standalone component.
- **Evaluation.** A batch runner over scenarios, controllers and random seeds, with paired reductions and 95 % confidence intervals, and scripts that plot the results.

## Results

All numbers come from simulation of one isolated junction. The metric is the average stopped time per vehicle over a 600 s run.

| Scenario | Fixed | Adaptive | Reduction |
|---|---|---|---|
| Light demand (5 seeds) | 21.13 s | 10.25 s | 51.5 % |
| Imbalanced demand (5 seeds) | 23.37 s | 14.38 s | 38.5 % |
| Footage demand, 350 veh/h (10 seeds) | 21.01 s | 14.08 s | 33.0 % ± 5.2 % |
| Footage demand, 500 veh/h (10 seeds) | 22.27 s | 18.43 s | 17.1 % ± 4.3 % |
| Footage demand, 700 veh/h (10 seeds) | 24.91 s | 23.63 s | 4.9 % ± 3.5 % |

The benefit of adaptive control is large when the junction has spare capacity and shrinks as it approaches saturation.

**Emergency preemption** (footage scenario with four ambulances, 5 seeds):

| Mode | Ambulance trip | Avg stopped time |
|---|---|---|
| Fixed | 100.4 s | 25.75 s |
| Adaptive | 65.8 s | 23.28 s |
| Adaptive + preemption | 44.3 s | 24.92 s |

Free flow through the junction takes about 33 s. Preemption brings the ambulance close to that, at a cost of about 7 % in the stopped time of other vehicles. It remains useful when the detection range is cut from 300 m down to 50 m.

## Getting started

### Requirements

- Python 3.10 or newer
- [SUMO](https://sumo.dlr.de/) with the `SUMO_HOME` environment variable set to its install folder
- A GPU is optional (it is only needed to retrain the detector)

### Install

```bash
git clone <repository-url>
cd traffic-ai-project
python -m venv venv
venv\Scripts\activate          # Windows; on Linux/macOS: source venv/bin/activate
pip install ultralytics opencv-python matplotlib
```

Video clips are not included in the repository. Put your own clips in `detection/sample_footage/`.

## Usage

Run these from the project folder with the virtual environment active.

| Command | Purpose |
|---|---|
| `python sumo_sim/v2_3lane/build_network.py` | Build the three-lane left-hand network |
| `python sumo_sim/v2_3lane/generate_scenarios.py` | Write scenario route and configuration files |
| `python detection/pick_line.py clip.mp4` | Choose the counting line on a clip |
| `python detection/count.py clip.mp4 --line "name:x1,y1,x2,y2"` | Count vehicles crossing the line |
| `python detection/counts_to_rates.py --target-max 700` | Convert counts to scaled arm demand |
| `python evaluation/run_batch.py --scenarios footage --seeds 1-10 --modes fixed,adaptive` | Run a batch of experiments |
| `python evaluation/plot_load_curve.py` | Plot the load curve and paired reductions |
| `python detection/emergency_detect.py clip.mp4 --conf 0.7` | Detect emergency vehicles in a video |

## Project structure

```
traffic-ai-project/
├── sumo_sim/
│   ├── v1_1lane/            first version, single lane (kept for reference)
│   └── v2_3lane/            active network, scenario generator, scenarios
├── control/
│   ├── signal_utils.py      phase and signal-state construction
│   ├── engine.py            shared engine: fixed, adaptive, preemption
│   ├── baseline_controller.py
│   └── adaptive_controller.py
├── emergency/
│   └── preemption.py        emergency request detection in the simulation
├── evaluation/
│   ├── run_batch.py         batch runner (results in results/)
│   └── plot_load_curve.py
└── detection/
    ├── detect.py            detection test on a clip
    ├── pick_line.py         choose the counting line
    ├── count.py             vehicle counter
    ├── counts_to_rates.py   counts to scenario demand
    ├── emergency_detect.py  emergency-vehicle detection on video
    ├── make_negatives.py    background frames for training
    └── weights/             fine-tuned emergency-vehicle weights
```

## Limitations

- Results are from simulation of a single junction. Driver behaviour, pedestrians and two-wheelers are not modelled.
- The demand scenario is built from four short clips from different roads, used as the four arms. Turn shares are assumed (70/15/15) and the counts are scaled to a chosen peak.

## Roadmap

- Train on an India-specific traffic dataset (UVH-26) for denser, mixed traffic.
- Connect the counter and the emergency detector to the controller end to end.
- Add a reinforcement-learning controller and compare it with the adaptive controller.
- Extend to several junctions with coordination.
- Build a dashboard to explore scenarios and controller behaviour.

## Acknowledgements

- Built with [SUMO](https://sumo.dlr.de/) and TraCI, [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics), ByteTrack and OpenCV. 
- The emergency-vehicle detector was fine-tuned on a public Roboflow Universe dataset: 
- [Emergency Vehicles Det Computer Vision Dataset, by University of Bahrain](https://universe.roboflow.com/university-of-bahrain-jo5ea/emergency-vehicles-det/dataset/6)