# LeanLLM feasibility test

80 prompts; large model needed on 21. ML router tested with 5-fold cross-validation.
Hand-checked labels: 20; agreement with the main judge: 75%.
Two AI judges (Qwen 3.8 27B, gpt-oss-120b) agreed on 79% (Cohen's kappa 0.47).

| Router                | Correct routing   | Handled locally   | Quality vs large   |   Hard prompts missed | Cost per 1,000 prompts (£)   | Energy per 1,000 prompts (Wh)   | Avg response time (s)   |
|:----------------------|:------------------|:------------------|:-------------------|----------------------:|:-----------------------------|:--------------------------------|:------------------------|
| All to large model    | –                 | 0%                | 100%               |                     0 | £0.39                        | 240 Wh                          | 0.9 s                   |
| All to small model    | –                 | 100%              | 74%                |                    21 | £0.00                        | 77 Wh                           | 13.8 s                  |
| Rules-based router    | 70%               | 69%               | 88%                |                    10 | £0.22                        | 114 Wh                          | 7.3 s                   |
| General LLM as router | 80%               | 86%               | 84%                |                    13 | £0.21                        | 328 Wh                          | 10.4 s                  |
| LeanLLM ML router     | 59%               | 70%               | 81%                |                    15 | £0.17                        | 117 Wh                          | 8.4 s                   |

**Headline:** LeanLLM handled 70% of prompts locally, cutting cost by 57% and estimated energy by 51% versus sending everything to the large model, while answering 81% of prompts well. Rules routed correctly 70% of the time; the ML router 59%.
