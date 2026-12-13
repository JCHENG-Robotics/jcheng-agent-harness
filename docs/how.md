# Reading the learning validator

At jcheng-learning 5a60e135fbd58c782f7762f521c7d82b87e4fa04, src/jcheng_learning/validate/engine.py line 930 creates a Validator. Its run method at 861 attempts loading, walks episodes and aggregates failures even when validation fails. _check_episode at 389 compares frame_index at 525. It checks t_ns separately and explicitly excludes booleans there. The failing frame check records DQ-T03 and continues scanning. Correct only a derived fixture and regenerate its checksums before retesting. Never re-sign original recordings.

The equal comparison explains a possible false acceptance of False at index zero. Reproduce with PYTHONPATH=src python3 tools/how.py in the original workspace. Find the smallest counterexample at the next index. Explain why matching the schema of a quality report cannot establish that every frame had a valid type. The AST report covers calls and source lines. It cannot resolve runtime dispatch or demonstrate physical behavior.
