from flask import Blueprint, jsonify, request
import pymysql
import os
import numpy as np
import pandas as pd
from config.config import Config

ml_bp = Blueprint('ml', __name__)

# ── Chargement des artifacts ──────────────────────────────────────────────────
BASE = os.path.join(os.path.dirname(__file__), '..', 'models')

_model      = None
_cause_map  = None
_gov_map    = None

def load_ml():
    global _model, _cause_map, _gov_map
    try:
        import joblib
        _model     = joblib.load(os.path.join(BASE, 'model_xgb_fraude.pkl'))
        cfg        = joblib.load(os.path.join(BASE, 'model_xgb_config.pkl'))
        _cause_map = cfg['cause_map']
        _gov_map   = cfg['gov_map']
        print(f"✅ XGBoost chargé — {_model.n_features_in_} features")
    except Exception as e:
        print(f"⚠️  Modèle non disponible : {e}")

load_ml()

# ── Bins de discrétisation (calés sur les données d'entraînement) ─────────────
# delai_declaration_jours  → 5 bins, target-encoding approximé
DELAI_BINS   = [0, 5, 15, 30, 90, 400]
DELAI_ENC    = {0: 0.002, 1: 0.005, 2: 0.008, 3: 0.012, 4: 0.018}

# montant_sap → 5 bins, target-encoding approximé
MONTANT_BINS = [0, 3000, 8000, 20000, 60000, 600000]
MONTANT_ENC  = {0: 0.003, 1: 0.006, 2: 0.009, 3: 0.014, 4: 0.020}

def bin_encode(val, bins, enc):
    """Reproduit pd.cut + target-encode du notebook."""
    for i in range(len(bins) - 1):
        if bins[i] <= float(val) < bins[i + 1]:
            return enc[i]
    return enc[len(enc) - 1]

# ── DB ────────────────────────────────────────────────────────────────────────
def get_db():
    return pymysql.connect(
        host=Config.DB_HOST, user=Config.DB_USER,
        password=Config.DB_PASSWORD, database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

# ── Facteurs explicatifs (indépendants du moteur) ─────────────────────────────
def compute_facteurs(d):
    facteurs = []
    montant      = float(d.get('montant_sap', 0))
    valeur       = float(d.get('valeur_venale', 1)) or 1
    ratio        = montant / valeur
    delai_decl   = float(d.get('delai_declaration_jours', 0))
    delai_sous   = float(d.get('delai_apres_souscription_jours', 365))
    freq         = float(d.get('frequence_sinistre', 0))
    score_cli    = float(d.get('score_risque_client', 30))
    coeff_bm     = float(d.get('coefficient_bonus_malus', 1.0))
    cum_sin      = float(d.get('cumule_sinistre', 0))
    cum_prime    = float(d.get('cumule_prime', 1)) or 1
    degats       = int(d.get('degats_corporels', 0))
    expert       = int(d.get('intervention_expert', 0))

    if ratio > 0.9:
        facteurs.append({'label': 'Ratio sinistre/valeur vénale critique (>90%)', 'impact': 'high',   'valeur': f'{ratio:.2f}'})
    elif ratio > 0.6:
        facteurs.append({'label': 'Ratio sinistre/valeur vénale élevé',           'impact': 'medium', 'valeur': f'{ratio:.2f}'})

    if delai_decl > 30:
        facteurs.append({'label': 'Déclaration très tardive',   'impact': 'high',   'valeur': f'{int(delai_decl)}j'})
    elif delai_decl > 10:
        facteurs.append({'label': 'Déclaration tardive',         'impact': 'medium', 'valeur': f'{int(delai_decl)}j'})

    if delai_sous < 5:
        facteurs.append({'label': 'Sinistre < 5j après souscription',   'impact': 'high',   'valeur': f'{int(delai_sous)}j'})
    elif delai_sous < 30:
        facteurs.append({'label': 'Sinistre peu après souscription',     'impact': 'medium', 'valeur': f'{int(delai_sous)}j'})

    if freq > 3:
        facteurs.append({'label': 'Fréquence sinistres très élevée',   'impact': 'high',   'valeur': f'{freq:.2f}/an'})
    elif freq > 2:
        facteurs.append({'label': 'Fréquence sinistres élevée',         'impact': 'medium', 'valeur': f'{freq:.2f}/an'})

    if score_cli > 70:
        facteurs.append({'label': 'Score risque client très élevé',    'impact': 'high',   'valeur': f'{score_cli:.0f}/100'})
    elif score_cli > 50:
        facteurs.append({'label': 'Score risque client élevé',          'impact': 'medium', 'valeur': f'{score_cli:.0f}/100'})

    if coeff_bm > 1.25:
        facteurs.append({'label': 'Coefficient bonus-malus en malus élevé', 'impact': 'medium', 'valeur': f'{coeff_bm:.2f}'})

    ratio_cum = cum_sin / cum_prime
    if ratio_cum > 3:
        facteurs.append({'label': 'Ratio cumulé sinistres/primes très élevé', 'impact': 'high',   'valeur': f'{ratio_cum:.2f}'})
    elif ratio_cum > 1.5:
        facteurs.append({'label': 'Ratio cumulé sinistres/primes élevé',      'impact': 'medium', 'valeur': f'{ratio_cum:.2f}'})

    if degats == 0 and expert == 0:
        facteurs.append({'label': 'Aucun dégât corporel ni expertise', 'impact': 'low', 'valeur': 'Oui'})

    return facteurs

# ── Prédiction XGBoost ────────────────────────────────────────────────────────
def predict_xgb(d):
    cause_mean = np.mean(list(_cause_map.values()))
    gov_mean   = np.mean(list(_gov_map.values()))

    cause_enc = _cause_map.get(d.get('cause_exacte', ''), cause_mean)
    gov_enc   = _gov_map.get(d.get('gouvernorat', ''),    gov_mean)
    delai_enc   = bin_encode(d.get('delai_declaration_jours', 3),   DELAI_BINS,   DELAI_ENC)
    montant_enc = bin_encode(d.get('montant_sap', 5000),             MONTANT_BINS, MONTANT_ENC)

    X = pd.DataFrame([{
        'score_risque_client':            float(d.get('score_risque_client', 37)),
        'delai_declaration_enc':          delai_enc,
        'delai_apres_souscription_jours': float(d.get('delai_apres_souscription_jours', 180)),
        'ratio_sinistre_valeur_venale':   float(d.get('ratio_sinistre_valeur_venale', 0.2)),
        'montant_sap_enc':                montant_enc,
        'montant_moyen_sinistre_client':  float(d.get('montant_moyen_sinistre_client', 5000)),
        'degats_corporels':               int(d.get('degats_corporels', 0)),
        'intervention_expert':            int(d.get('intervention_expert', 0)),
        'coefficient_bonus_malus':        float(d.get('coefficient_bonus_malus', 1.0)),
        'prime_nette_annuelle':           float(d.get('prime_nette_annuelle', 600)),
        'frequence_sinistre':             float(d.get('frequence_sinistre', 1.69)),
        'franchise':                      float(d.get('franchise', 150)),
        'plafond_indemnisation':          float(d.get('plafond_indemnisation', 10000)),
        'puissance_fiscale':              int(d.get('puissance_fiscale', 6)),
        'valeur_venale':                  float(d.get('valeur_venale', 30000)),
        'annee_mise_circulation':         int(d.get('annee_mise_circulation', 2015)),
        'cause_exacte_enc':               cause_enc,
        'lieu_sinistre_gov_enc':          gov_enc,
        'cumule_sinistre':                float(d.get('cumule_sinistre', 5000)),
        'cumule_prime':                   float(d.get('cumule_prime', 8000)),
    }])
    return float(_model.predict_proba(X)[0][1])

# ── Fallback heuristique ──────────────────────────────────────────────────────
def predict_heuristique(d):
    facteurs = compute_facteurs(d)
    weights  = {'high': 0.22, 'medium': 0.11, 'low': 0.04}
    score    = sum(weights.get(f['impact'], 0) for f in facteurs)
    return min(score, 0.98)

# ── Routes ────────────────────────────────────────────────────────────────────
@ml_bp.route('/api/ml/predict', methods=['POST'])
def predict_fraud():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Données manquantes'}), 400
    try:
        facteurs = compute_facteurs(data)

        if _model is not None:
            try:
                proba  = predict_xgb(data)
                source = 'XGBoost'
            except Exception as e:
                print(f"XGBoost predict error: {e}")
                proba  = predict_heuristique(data)
                source = 'Heuristique (fallback)'
        else:
            proba  = predict_heuristique(data)
            source = 'Heuristique SmartAssur'

        score_pct = round(proba * 100, 1)

        # Seuils du notebook : 0.70 = FRAUDE, 0.40 = SUSPECT
        if proba >= 0.70:
            verdict       = 'FRAUDE'
            verdict_label = 'Fraude probable'
            verdict_color = 'red'
            recommandation = ("Bloquer le paiement immédiatement. "
                              "Ouvrir une enquête formelle et convoquer un expert contradictoire.")
        elif proba >= 0.40:
            verdict       = 'SUSPECT'
            verdict_label = 'Dossier suspect'
            verdict_color = 'orange'
            recommandation = ("Demander des pièces justificatives complémentaires. "
                              "Planifier une expertise sur site avant tout règlement.")
        else:
            verdict       = 'LEGITIME'
            verdict_label = 'Dossier légitime'
            verdict_color = 'green'
            recommandation = "Traitement standard. Procéder au règlement selon les conditions du contrat."

        return jsonify({
            'score':           score_pct,
            'score_raw':       proba,
            'verdict':         verdict,
            'verdict_label':   verdict_label,
            'verdict_color':   verdict_color,
            'recommandation':  recommandation,
            'facteurs_risque': facteurs,
            'source_modele':   source,
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@ml_bp.route('/api/ml/stats', methods=['GET'])
def get_ml_stats():
    db = get_db()
    try:
        with db.cursor() as c:
            c.execute("SELECT COUNT(*) as t FROM fraudes")
            total = c.fetchone()['t']
            c.execute("SELECT COUNT(*) as t FROM fraudes WHERE statut_validation='Validee'")
            confirmes = c.fetchone()['t']
            c.execute("SELECT COUNT(*) as t FROM fraudes WHERE statut_validation='EN_ATTENTE'")
            attente = c.fetchone()['t']
            c.execute("SELECT score_fraude FROM fraudes WHERE score_fraude IS NOT NULL")
            scores = [float(r['score_fraude']) for r in c.fetchall()]

        dist = {'Légitime (<40%)': 0, 'Suspect (40-70%)': 0, 'Fraude (≥70%)': 0}
        for s in scores:
            if   s < 0.40: dist['Légitime (<40%)']  += 1
            elif s < 0.70: dist['Suspect (40-70%)']  += 1
            else:           dist['Fraude (≥70%)']    += 1

        return jsonify({
            'total_analyses':        total,
            'fraudes_confirmees':    confirmes,
            'en_attente_validation': attente,
            'precision_estimee':     round(confirmes / total * 100, 1) if total else 0,
            'distribution_scores':   dist,
            'modele_actif':          'XGBoost' if _model else 'Heuristique',
        }), 200
    finally:
        db.close()
