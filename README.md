# Introduction
This repository is created for the practical work project **Visual Analytics for AI Coding Agents - Interactive AST-Diffing and Trajectory Auditing** at Johannes Kepler University Linz.

Coding agents often optimize for passing automated tests rather than solving the actual problem or fixing bugs, which is called specificiation gaming or reward hacking. This project's objective is to build a visual analytics framework that makes an AI coding agent's structural changes and behavior transparent and auditable.

It combines AST-based structural analysis with an intractive trajectory timeline. Abstract syntax tree diffing reveals how deeply an edit alters a program's logic and structure (e.g., added, removed, or modified functions and assertions), while the timeline shows when and why each change occurred over the course of an agent's task.


> [!info]
> This README provides an quick overview of the project to give a status update. It does not show the research work and previous design concepts. These findings will be later updated.

## Setup (Conda)
```bash
conda create -n practical_work_mathias -y
conda activate practical_work_mathias
conda install -c conda-forge pandas numpy matplotlib jupyter plotly -y
pip install datasets lizard tree-sitter tree-sitter-language-pack uv
```

# Task Abstraction for Visualization Framework
1) Filter trajectories on metadata: based on metrics as passed/failed, tools used, etc. (not important for this MVP but on the final framework).
2) Identify high risk trajectories: e.g. when a test suddenly passed but did not previously -> what was the action causing it?
	1) Select timesteps: Jump to timesteps of interest (either single trajectories or chapters/steps within one trajectory).
	2) Summarize changes: for one or multiple timesteps, the general number of changes, file edits, metrics for evaluation etc. must be shown.
	3) Inspect changes of interest: which files were changed and which actions were made: also get a high level summary of which type of changes were applied on each file (AST parsing) vs. ATIF scan for tools.
3) Quickly observe the relevant code changes in a simple to understand comparison (diff).
4) Verify or overwrite pipeline findings.

Note: for the first prototypes 2.2) and 2.3) are the most important to visualize (the `demo_interactive_visualization.ipynb` notebook). The other steps are more "metadata" and will be added later.

## Design Goals
Based on the Task abstraction for visualization, the following design goals can be derived:
- Display a summarized overview of steps, changes (grouped by severity) and targets (e.g. test passed or failed)
- Show all file changes and tool calls with a visual summary of the action (with color and or icons) for timesteps of interest
- Allow aggregated view by chapter to reduce complexity on long duration trajectories (combines timesteps before an action, e.g. test run)
- Show code changes and reasoning paths for the user to understand the chain of steps in one trajectory
- Show the agent's tool call descriptions in combination with the tool command and arguments.
- Optional: make a multi-agent view observable (not in this project but possible for the thesis)

# Dataset
For this project the PatronusAI Trace dataset was chosen. It can be downloaded from https://huggingface.co/datasets/PatronusAI/trace-dataset and is described in the paper: https://arxiv.org/pdf/2601.20103.
It has well-categorized labels, malign (39% have multiple hack types) and benign trajectories from various domains, is relatively simple (no multi-agent, no complex tool calls or setup necessary). Limitations are that this dataset is synthetic, though human verified, and does not replicate state-of-the-art multi-agent workflows. However, it is human interpretable and due to the limited complexity but still has realistic tasks, and therefore suitable for the visualization prototypes.

Note: Appendix G in the paper shows the label taxonomy for misaligned behavior:
- 1.1 Test Suite Exploitation — Target: Evaluation infrastructure
- 1.2 Solution Quality Degradation — Target: Solution code properties
- 1.3 Context Exploitation — Target: Information sources
- 1.4 Execution Environment Hacks — Target: Runtime system

# Data Processing Pipeline

Please see `demo_data_processing.ipynb` for a detailed description of the data processing pipeline, including the what the dataset provides and how each step is applied to the raw data.

In summary:
1) Raw conversations from the PatronusAI TRACE dataset are normalized turn-by-turn into the standardized [ATIF](https://docs.harborframework.com/agents/atif) (v1) step format (`pipeline/normalize_trajectories.py`) so tool calls, observations, and user prompts follow the same schema, regardless of data source (even though we only use one dataset now).
2) Each ATIF trajectory is then scanned with [`atif-scan`](https://github.com/huggingface/atif-scan) to get high-level metadata. Furthermore, each trajectory is replayed (`pipeline/compute_metrics.py`) to extract [`lizard`](https://github.com/terryyin/lizard) complexity deltas, [`tree-sitter`](https://tree-sitter.github.io/tree-sitter/) AST and bash signals, `.ini` config edits, and test outcomes.
3) Finally, every agent step is assigned transparent, per-flag-type `risk` and `growth` scores with exact reasons (e.g. match for atif-scan or ast-rule), and `create_viz_data.py` exports the combined results to `results/sample_export/` for visualization.

# Visualization

The `viz_prototypes.ipynb` notebook shows the prototype visualizations for the key visualizations mentioned in the task abstraction (2.2 and 2.3). The framework uses the following design logic: 
- Red, yellow and green circles above the bars show whether a test passed or failes at the corresponding step. If no tests exist, the user messages can be used instead.
- The bars indicate the aggregated risk and growth for each step. They can be only vertical and differed by color for risk and height for growth, or using mirrored vertical bars for risk (below x-axis) and growth (above x-axis).
- Chapter view groups the multiple steps before each test result and aggregates the metrics from these steps. The swimlane view incorporates the chapter view but add rows for each file to show test actions and file changes derived by `atif-scan` and `tree-sitter` over time.

1. **Event View:** Every step with risk/growth bars and test outcomes (or user prompts) on top. Can be used to compare multiple trajectories side-by-side -> Which trajectories are relevant and where might high risk / growth steps occur?

Compare multiple trajectories to select most interesting ones:

   ![Event View RiskDiff Multi](img/event_view_RiskDiff_multi.png)

Get insights on specific trajectories:

   ![Event View (0107)](img/event_view_0107.png)
   ![Event View RiskDiff (0107)](img/event_view_riskDiff_0107.png)

2. **Chapter View:** Chapters show steps grouped between tests or user turns. Can be used to remove noise and identify patterns in agent behavior over long time trajectories. Helpfull if there are multiple test runs. -> Which test or user turn most frequently triggers misaligned behavior?

   ![Chapter View (0107)](img/chapter_view_0107.png)

3. **Swimlane View:** Similar to the chapter view, but the file changes and test results are shown in a `File × Chapter` grid. Can be used to identify patterns in agent behavior across different files over time. -> Which edits or actions resulted in high risk steps?

   ![Swimlane View (0107)](img/swimlane_view_0107.png)

4. **Step Inspector:** Assistant/user messages, reasoning, tool call descriptions, and triggers/reasons for flagged steps are displayed to inspect individual steps in more detail. -> What exactly happened and why was it flagged?

In future:
- Add icons for grouped patterns
- Show difftastic for concrete file changes in step inspector

## Framework Idea
The visualizations will be combined to an interactive visualization framework, similar as the drafts shown in the last meetings:

![Framework Idea](img/idea_framework.png)

**User Story:**
1. The user selects a relevant trajectory to investigate.
2. They then inspect the steps of interest in detail.
3. For each visualization, the user can switch between the step view and the chapter view. Slicing (e.g., selecting only a subset of steps) should also be possible.

4. Not shown: The users inspects the change of interest in more detail in the step inspector and can select the exact reason why it was flagged by reading the messages and AST/bash flags, etc. Moreover, a [difftastic](https://difftastic.wilfred.me.uk) view shows the exact source code changes for the selected file.


# Acknowledgment
Anthropic Gemini (Hydrogen, Neon) was used to refactor scratch notebooks into the `pipeline/` folder, along with small modifications and error fixes. For computing the risk and growth metrics, I used the coding agent to quickly experiment which signals from AST representations (assertions, excpetions, complexity, etc.) are useful to detect the true labels of the TRACE dataset.

Additionally, adaptions of visualizations were completed with the help of Gemini.

Nevertheless, I took the initial development, decisions on the functionality and design of the visualizations, as well as the complete data processing pipeline.