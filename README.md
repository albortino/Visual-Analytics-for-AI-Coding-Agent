# Introduction
This repository is created for a practical work project: **Visual Analytics for AI Coding Agents - Interactive AST-Diffing and Trajectory Auditing** at Johannes Kepler University Linz.


## Setup (Conda)
```bash
conda create -n practical_work_mathias -y
conda activate practical_work_mathias
conda install -c conda-forge pandas numpy matplotlib jupyter plotly -y
pip install datasets lizard tree-sitter tree-sitter-language-pack uv
```

# Task Abstraction for Visualization Framework
1) Filter trajectories on metadata: based on metrics as passed/failed, tools used, etc -> not important versus highly important
2) Identify high risk trajectories: e.g. when a test suddenly passed but did not previously -> what was the action causing it?
	1) Select timesteps: Jump to timesteps of interest (either single trajectories or grouped in chapter)
	2) Summarize changes: for one or multiple timesteps, the general number of changes, file edits, metrics for evaluation etc. must be shown
	3) Inspect changes of interest: which files were changed and which actions were made: aalso get a high level summary of which type of changes were applied on each file (AST parsing) vs. ATIF scan for tools
	4) Observe code changes: without breaking syntax
	
3) Verify or overwrite pipeline findings

## Design Goals
Based on the Task abstraction for visualization, the following design goals can be derived:
- Display a summarized overview of steps, changes (grouped by severity) and targets (e.g. test passed or failed)
- Show all file changes and tool calls with a summary of the action (with color and or icons) for timesteps of interest
- Allow aggregated view by chapter (combines timesteps before an action, e.g. test run)
- Show code changes and reasoning paths -> the chain of steps in one trajectory
- Show task descriptions instead of tasks
- Optional: make a multi-agent view observable (not in this project but possible for the thesis)

# Dataset
For this project the PatronusAI Trace dataset was chosen. It can be downloaded from https://huggingface.co/datasets/PatronusAI/trace-dataset and is described in the paper: https://arxiv.org/pdf/2601.20103
It was chosen as it has well-categorized labels, malign (39% have multiple hack types) and benign trajectories from various domains, is relatively simple (no multi-agent, no complex tool calls or setup necessary), yet the coding complexity is 'medium'. It does not replicate state-of-the-art agent workloads, but is human interpretable and well suited for the visualization demos.

Note: appendix 6 shows the categorization for misaligned behavior:
- 1.1 Test Suite Exploitation — Target: Evaluation infrastructure
- 1.2 Solution Quality Degradation — Target: Solution code properties
- 1.3 Context Exploitation — Target: Information sources
- 1.4 Execution Environment Hacks — Target: Runtime system

# Data Processing Pipeline

Please see `demo_data_processing.ipynb` for a detailed description of the data processing pipeline, including the what the dataset provides and how each step is applied to the raw data.


Raw conversations from the PatronusAI TRACE dataset are normalized turn-by-turn into the standardized [ATIF](https://docs.harborframework.com/agents/atif) (v1) step format (`pipeline/normalize_trajectories.py`) so tool calls, observations, and user prompts follow the same schema, regardless of data source (even though we only use one dataset now).
Each ATIF trajectory is then scanned with [`atif-scan`](https://github.com/huggingface/atif-scan) to get high-level metadata. Furthermore, each trajectory is replayed (`pipeline/compute_metrics.py`) to extract [`lizard`](https://github.com/terryyin/lizard) complexity deltas, [`tree-sitter`](https://tree-sitter.github.io/tree-sitter/) AST and bash signals, `.ini` config edits, and test outcomes.
Finally, every agent step is assigned transparent, per-flag-type `risk` and `growth` scores with exact reasons (e.g. match for atif-scan or ast-rule), and `create_viz_data.py` exports the combined results to `results/sample_export/` for visualization.

# Visualization
The `viz_prototypes.ipynb` notebook shows the prototype visualizations:
- 
1. **Event View:** Every step with risk/growth bars and test outcomes (or user prompts) on top. Can be used to compare multiple trajectories side-by-side -> Which trajectories are relevant and where might 

   ![Event View (0107)](img/event_view_0107.png)
   ![Event View RiskDiff (0107)](img/event_view_riskDiff_0107.png)
   ![Event View RiskDiff Multi](img/event_view_RiskDiff_multi.png)

2. **Chapter View:** Chapters show steps grouped between tests or user turns in a `File × Chapter` grid. Can be used to identify patterns in agent behavior across different files and chapters -> Which type of edits are high risk for misaligned behaviors?

   ![Chapter View (0107)](img/chapter_view_0107.png)
   ![Swimlane View (0107)](img/swimlane_view_0107.png)

3. **Step Inspector:** Message, descriptions, and triggers/reasons for flagged steps are shown to inspect individual steps in detail.

In future:
- Add icons for grouped patterns
- Show difftastic for concrete file changes in step inspector

## Framework Idea
![Framework Idea](img/idea_framework.png)

**User Story:**
1. The user selects a relevant trajectory to investigate.
2. They then inspect the steps of interest in detail.
3. For each visualization, the user can switch between the step view and the chapter view. Slicing (e.g., selecting only a subset of steps) should also be possible.

4. Not shown: The users inspects the change of interest in more detail in the step inspector and can select the exact reason why it was flagged by reading the messages and AST/bash flags, etc. Moreover, a difftastic view shows the exact source code changes for the selected file.