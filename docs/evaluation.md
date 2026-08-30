# Evaluation protocol

`POST /api/evaluation/run` creates a seeded synthetic dataset and uses a 75/25 stratified holdout. It trains a fresh standard model on the training partition and evaluates standard ML and the adaptive model on the holdout partition. The rule baseline is evaluated on the same test partition.

Reported classification metrics:

- Precision, Recall, F1
- ROC-AUC, PR-AUC
- False positive rate and false negative rate
- Confusion matrix

Reported attack metrics:

- Attack diversity, scenario and transaction count
- Mutation count
- Attack detection rate and attack success rate

Reported fidelity components:

- Transaction, behavior, graph, temporal, sequence, constraint, and feature realism

Reported resilience metrics:

- Initial detection, mutated detection, and recovery after adaptation
- Adaptation gain

All empirical scores are calculated at runtime from synthetic data. Gemini novelty/realism/coherence/payment-relevance scores, when present, are qualitative critique values and are not ML evaluation metrics. Fidelity is a synthetic realism/fidelity proxy and must not be interpreted as performance on Mastercard data.
