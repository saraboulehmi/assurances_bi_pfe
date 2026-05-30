from flask import Blueprint, jsonify, request
import pymysql
from config.config import Config

dashboard_bp = Blueprint('dashboard', __name__)

def get_db():
    return pymysql.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

def agence_filter(alias='s'):
    """
    Retourne (clause_sql, params) selon le paramètre ?code_agence=BIATxx.
    Si absent ou vide → pas de filtre (admin / siège voient tout).
    alias = alias SQL de la table sinistres dans la requête.
    """
    code = request.args.get('code_agence', '').strip()
    if not code:
        return '', []
    # On joint contrats + agences pour filtrer par code_agence
    join  = f" LEFT JOIN contrats _ct ON {alias}.num_contrat = _ct.num_contrat "
    where = " AND _ct.code_agence = %s "
    return join, where, [code]

def build_agence_parts():
    """Retourne (join_sql, where_sql, params) pour le filtre agence."""
    code = request.args.get('code_agence', '').strip()
    if not code:
        return '', '', []
    join  = " LEFT JOIN contrats _ct ON s.num_contrat = _ct.num_contrat "
    where = " AND _ct.code_agence = %s "
    return join, where, [code]


@dashboard_bp.route('/api/dashboard/stats', methods=['GET'])
def get_stats():
    join_sql, where_sql, params = build_agence_parts()
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(
                f"SELECT COUNT(*) as total FROM sinistres s {join_sql} "
                f"WHERE s.statut_sinistre = 'En cours' {where_sql}",
                params
            )
            sinistres_en_cours = cursor.fetchone()

            cursor.execute(
                f"SELECT COUNT(*) as total FROM fraudes f "
                f"LEFT JOIN sinistres s ON f.num_sinistre = s.num_sinistre "
                f"{join_sql.replace('s.num_contrat','s.num_contrat')} "
                f"WHERE f.statut_validation = 'EN_ATTENTE' {where_sql}",
                params
            )
            fraudes_suspectes = cursor.fetchone()

            cursor.execute(
                f"SELECT SUM(s.montant_sap) as total FROM sinistres s {join_sql} "
                f"WHERE s.statut_sinistre = 'En cours' {where_sql}",
                params
            )
            montant_expose = cursor.fetchone()

            cursor.execute(
                f"SELECT COUNT(*) as total FROM sinistres s {join_sql} WHERE 1=1 {where_sql}",
                params
            )
            total_sinistres = cursor.fetchone()

            cursor.execute(
                f"SELECT COUNT(*) as total FROM sinistres s {join_sql} "
                f"WHERE s.statut_sinistre IN ('Cloture', 'Regle') {where_sql}",
                params
            )
            sinistres_clotures = cursor.fetchone()

        taux = 0
        if total_sinistres['total'] > 0:
            taux = round((sinistres_clotures['total'] / total_sinistres['total']) * 100, 2)

        return jsonify({
            'sinistres_en_cours': sinistres_en_cours['total'],
            'fraudes_suspectes': fraudes_suspectes['total'],
            'montant_total_expose': float(montant_expose['total'] or 0),
            'taux_resolution': taux
        }), 200
    finally:
        db.close()


@dashboard_bp.route('/api/dashboard/evolution', methods=['GET'])
def get_evolution():
    join_sql, where_sql, params = build_agence_parts()
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(f"""
                SELECT
                    DATE_FORMAT(s.date_survenance, '%Y-%m') as mois,
                    COUNT(*) as nb_sinistres,
                    SUM(s.montant_sap) as montant_total
                FROM sinistres s
                {join_sql}
                WHERE s.date_survenance >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
                {where_sql}
                GROUP BY mois
                ORDER BY mois
            """, params)
            evolution = cursor.fetchall()
        return jsonify(evolution), 200
    finally:
        db.close()


@dashboard_bp.route('/api/dashboard/repartition', methods=['GET'])
def get_repartition():
    join_sql, where_sql, params = build_agence_parts()
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(f"""
                SELECT s.cause_exacte as type, COUNT(*) as total
                FROM sinistres s
                {join_sql}
                WHERE 1=1 {where_sql}
                GROUP BY s.cause_exacte
                ORDER BY total DESC
                LIMIT 10
            """, params)
            repartition = cursor.fetchall()
        return jsonify(repartition), 200
    finally:
        db.close()


@dashboard_bp.route('/api/dashboard/montants', methods=['GET'])
def get_montants():
    join_sql, where_sql, params = build_agence_parts()
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(f"""
                SELECT
                    DATE_FORMAT(s.date_survenance, '%Y-%m') as mois,
                    SUM(s.montant_sap) as montant_total
                FROM sinistres s
                {join_sql}
                WHERE s.date_survenance >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
                {where_sql}
                GROUP BY mois
                ORDER BY mois
            """, params)
            montants = cursor.fetchall()
        return jsonify(montants), 200
    finally:
        db.close()


@dashboard_bp.route('/api/dashboard/carte', methods=['GET'])
def get_carte():
    join_sql, where_sql, params = build_agence_parts()
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(f"""
                SELECT
                    s.lieu_sinistre_gov AS gouvernorat,
                    COUNT(*) AS nb_sinistres,
                    ROUND(AVG(s.montant_sap), 0) AS cout_moyen,
                    ROUND(SUM(s.indicateur_fraude) / COUNT(*) * 100, 2) AS taux_fraude
                FROM sinistres s
                {join_sql}
                WHERE s.lieu_sinistre_gov IS NOT NULL
                  AND s.lieu_sinistre_gov != 'INCONNU'
                  {where_sql}
                GROUP BY s.lieu_sinistre_gov
                ORDER BY nb_sinistres DESC
            """, params)
            rows = cursor.fetchall()
        return jsonify(rows), 200
    finally:
        db.close()