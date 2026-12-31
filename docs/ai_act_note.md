# EU AI Act classification note

> This is a learning artefact, not legal advice. Verify every statement against the official text
> of Regulation (EU) 2024/1689 before relying on it in a production or compliance context.

## System description
Batch fraud-scoring model (LightGBM) that ranks synthetic payment transactions for human analyst review, attaching per-alert SHAP feature attributions. Demonstration only on synthetic PaySim data.

## Classification reasoning (Regulation (EU) 2024/1689)
1. **Is it an "AI system" under the Act?** Yes, under Article 3(1): a machine-based system that infers from input features (`amount`, `type`, `hour_of_day`, `dest_is_merchant`) to generate risk scores that influence human triage decisions.
2. **Prohibited practices (Article 5)?** No: it does not involve subliminal manipulation, exploitation of vulnerabilities, social scoring, biometric categorisation, or untargeted facial scraping.
3. **High-risk (Annex III)?** Under Annex III, point 5(b) (creditworthiness / credit-scoring of natural persons), the regulation explicitly carves out AI systems used for the **purpose of detecting financial fraud**. Because this system is used solely for fraud triage (not creditworthiness, pricing, or automated denial), it falls outside that high-risk category in this scope.
4. **Transparency obligations (Article 50)?** It is not a conversational chatbot, emotion-recognition, or synthetic-media/deepfake generator interacting directly with natural persons; however, in a live deployment, internal reviewers and affected customers should still be informed when automated risk scoring assists triage.
5. **Voluntary good practice adopted anyway:** documented model card ([docs/model_card.md](model_card.md)), per-alert SHAP reasons in `fact_alerts`, mandatory human review before action, and a proposed drift/precision monitoring plan.

## GDPR pointers (for a real deployment; the demo uses no personal data)
- **Lawful basis & purpose limitation (Article 6(1)(f) / Recital 47):** fraud prevention is a recognised legitimate interest, provided data collection is limited to what is necessary and balanced against data-subject rights.
- **Automated decision-making (Article 22):** a human analyst reviews every alert before any account action is taken, avoiding solely automated decisions with legal or similarly significant effects.
- **DPIA (Article 35):** a Data Protection Impact Assessment would be required before deploying large-scale transaction profiling on real customer data.

## Conclusion
In this demonstration scope, the system is a non-prohibited AI system that falls outside Annex III point 5(b) high-risk classification via the financial-fraud detection carve-out. Before any real-world deployment, an organisation would still need a formal legal review, a GDPR DPIA, live drift/precision monitoring, and documented human-in-the-loop override controls.
