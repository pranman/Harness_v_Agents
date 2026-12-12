# The function Google kept

Two machines can run the same job. Put it on one and it uses up the
last of the memory, leaving processors idle. Put it on the other and
there’s room for another job. A scheduler makes that choice again and again.

Google DeepMind [reports that a change to Google’s scheduler](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)
recovered an average of **0.7% of Google’s worldwide computing capacity**
that would otherwise have gone unused. By the time the team wrote about
it in May 2025, the change had been running in production for over a year.

The code fits in a few lines. [Figure 6 of the AlphaEvolve paper](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/AlphaEvolve.pdf#page=14)
shows a function that compares a job’s CPU and memory demands with what
a machine has left. Borg, Google’s scheduler, already knew which machines
could run the job. The new function helped rank those machines.

Much of the work happened before Borg used that function for the first time.
As [Alexander Novikov and colleagues describe](https://arxiv.org/abs/2506.13131),
Gemini models proposed code changes. AlphaEvolve ran candidates, kept
scores and fed promising programs back into the search. For Borg, the
team simulated historical workloads, tested the winning rule on fresh
data and checked the effect after rollout. Each new job gets the benefit
of the search for the price of evaluating a short formula.

That last distinction matters to anyone budgeting for a tool. The 0.7%
measures recovered capacity. It tells us little about how much the team
spent finding the rule, or how many times a smaller team would need to
use a program to justify building it.

## What makes a rule worth keeping?

Suppose a driver always visits the nearest remaining stop. That’s a
cheap decision, but it might leave a long trip home. In [ReEvo](https://ai4co.github.io/reevo/),
Haoran Ye and colleagues had a model compare pairs of scored rules and
suggest changes for the next generation. One rule weighs distances to
the stops still to come when choosing the next one. On 21 travelling
salesman examples, its tours averaged 14.6% above the optimal length.
The nearest-neighbour baseline averaged 25.4% above it.
[Table 2 and Heuristic 12, NeurIPS 2024](https://arxiv.org/pdf/2402.01145)
give the comparisons and the rule itself.

A longer route can still be a valid tour. A faster payments migration
that charges one customer twice has failed. In our [scripted rehearsal](STUDY.md#find-the-double-charge),
a patch did exactly that and then passed the check for an empty second
edit. Running the program twice answered a useful question. Counting
the charges answered a more important one.

## Does the next job still need a model?

In [Code as Policies](https://arxiv.org/abs/2209.07753), Jacky Liang and
colleagues had a language model write robot controllers. A program could
read an object’s current position and call an existing movement routine.
The robot already had ways to see and move. Likewise, our [payments interpreter](../harness_lab/study/program.py)
can already parse a call and format a decimal amount. The model writes
rules for when to use those operations. Give it a different set of
operations and the difficulty of the assignment changes.

Even a reusable function may need someone to call it. In [Large Language Models as Tool Makers](https://arxiv.org/abs/2305.17126),
Tianle Cai and colleagues used GPT-4 to write tools for reasoning tasks
and GPT-3.5 to apply them to new problems. They report comparable
performance at lower inference cost than using GPT-4 for both jobs.
Every new request still had a model in the loop.

[ReaComp](https://arxiv.org/pdf/2605.05485) went a step further.
Atharva Naik and colleagues gave coding agents worked examples of
reasoning and asked them to build search programs. On PBEBench-Hard,
the programs had to infer a sequence of string replacements from
examples. Taken together, seven solvers found a correct answer on
84.7% of tasks without any model calls at test time (Table 2).
That result depends on a restricted language of possible answers.
Building the solvers and running their searches still cost something.

In our [live payments pilot](STUDY.md#live-pilot), even the general agent
saved a tool on its first ticket in each run. It matched the program built
in advance on automatic completions. On six assignments it also left
ambiguous work untouched without telling anyone. The useful distinction
between those two programs was what happened when they **couldn’t** finish.

## How much difference did the harness make?

Anthropic’s [Building effective agents](https://www.anthropic.com/research/building-effective-agents)
draws a useful line between workflows whose steps the developer specifies
and agents that choose their own next step. It’s engineering guidance.
To measure the effect of a particular choice, such as which build logs to
show the model, we need a comparison on the same jobs.

In [Pairing Matters](https://arxiv.org/pdf/2610.32131), Lu Zhao,
Christopher M. Poskitt and David Lo ran three coding models with six
harnesses on 100 SWE-bench Verified tasks. Qwen3-Coder-Next resolved
63 tasks with OpenHands and 19 with AutoCodeRover (Table III). That
44-point spread was the largest they observed. With another model,
the order changed.

Yangze Liu and Zhongyi Han added a telling control in [What Does a Harness Buy? Tokens, Mostly](https://arxiv.org/abs/2610.04433)
(version 2, Figure 2). In a different study of seven models and three
harnesses, they also reran unchanged configurations. On 45 hard tasks,
swapping harnesses flipped a median 13% of pass/fail outcomes. Simply
running again flipped the same proportion. A flip can go either way.
Some model and harness pairings still showed substantial differences.

That’s why the [payment results](STUDY.md#what-clears-the-bar) count
24 distinct services even though we have 192 grades. Four approaches
and two runs let us compare answers to the same ticket. Only a new
service can tell us how the rule fares on the next one.
