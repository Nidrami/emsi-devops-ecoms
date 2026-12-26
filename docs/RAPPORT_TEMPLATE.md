# Rapport Final — Projet DevOps (CI/CD, IaC, Cloud & Monitoring)

**Étudiant :** `<Nom Prénom>`  
**Encadrant :** Said WAHID — EMSI  
**Dépôt Git :** `https://github.com/<user>/emsi-devops-ecoms`  
**Stack retenue :** Django · Docker · GitHub Actions · Terraform · Ansible · Azure · K3s · Prometheus · Grafana · Loki · Alertmanager

---

## 1. Contexte et objectifs
- Résumer le besoin (automatisation, reproductibilité, supervision proactive, sécurité).
- Présenter les 4 objectifs mesurables et les indicateurs cibles (99,5 % disponibilité, < 300 ms latence, < 5 min détection).

## 2. Architecture cible
- Insérer le schéma d'architecture (`docs/architecture.png` ou Mermaid depuis `README.md`).
- Justifier le choix de **Azure VM + K3s** (optimisation coûts étudiant + pertinence Terraform **et** Ansible).

## 3. Application et conteneurisation
- Présentation rapide de **MiniShop** (Auth, Catalogue, Panier, Commandes, `/health/live`, `/health/ready`, `/metrics`, logs JSON).
- Bonnes pratiques Dockerfile (multi-stage, image slim, utilisateur non-root `UID 10001`, zéro secret intégré).
- Capture : test local `docker compose up` et vérification `whoami` non-root.

## 4. Pipeline CI/CD & DevSecOps (GitHub Actions)
- Stratégie de branches (`main`, `develop`, `feature/*`) et protection de `main`.
- Étapes : Gitleaks → pytest + couverture → Bandit / SonarCloud → Build + Trivy (`CRITICAL` bloquant) → Push GHCR → Déploiement auto `recette` → Validation manuelle `prod` → Rollback < 5 min.
- Captures à inclure : pipeline vert, rapport de couverture, analyse SonarCloud/Bandit, échec volontaire Trivy/Gitleaks, validation manuelle `production`, rollback chronométré.

## 5. Infrastructure as Code (Terraform + Ansible)
- Modules Terraform (`network`, `compute`, `storage`) + état distant Azure verrouillé (`azurerm` backend).
- Playbook Ansible idempotent (UFW, fail2ban, K3s, Helm).
- Captures : `terraform apply`, seconde exécution Ansible (`changed=0`), `down.sh` puis `up.sh` en une seule commande.

## 6. Déploiement Cloud (Kubernetes / K3s)
- Environnements isolés : `dev`, `recette`, `prod`.
- Objets déployés : `Deployment`, `Service`, `Ingress`, `ConfigMap`, `Secret`, `HPA`, `RBAC`, `NetworkPolicy`, sondes `liveness`/`readiness`.
- Captures : `kubectl get all,hpa,netpol -n prod`, test de montée en charge HPA, application accessible via navigateur.

## 7. Supervision, Logs et Alertes
- Prometheus + Grafana + Loki/Promtail + Alertmanager.
- Captures : tableau de bord Grafana (disponibilité, latence p95, taux d'erreur, CPU/RAM), logs JSON dans Loki.
- Preuve des **3+ alertes testées** (`MiniShopAppDown`, `MiniShopHighErrorRate`, `MiniShopHighLatencyP95`, `MiniShopHighCPU`) avec captures Slack/Email.

## 8. Difficultés rencontrées et conclusion
- Exemples de problèmes résolus (état distant, droits non-root, politiques réseau, dimensionnement RAM sur B2s).
- Bilan et améliorations possibles (Argo CD GitOps, cert-manager Let's Encrypt, HashiCorp Vault, multi-node cluster).
