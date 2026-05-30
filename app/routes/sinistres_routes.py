from flask import Blueprint, jsonify
import pymysql
from config.config import Config

sinistres_bp = Blueprint('sinistres', __name__)

def get_db():
    return pymysql.connect(
        host=Config.DB_HOST, user=Config.DB_USER,
        password=Config.DB_PASSWORD, database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

@sinistres_bp.route('/api/sinistres', methods=['GET'])
def get_sinistres():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT
                    s.num_sinistre,
                    s.date_survenance,
                    s.statut_sinistre,
                    s.montant_sap,
                    s.cause_exacte,
                    s.indicateur_fraude,
                    s.lieu_sinistre_gov,
                    CASE
                       WHEN c.client_qualification_code = 'STE'
                       THEN c.client_rs                          -- ← raison sociale
                       WHEN c.client_nom IS NOT NULL
                       AND c.client_nom != ''
                       AND c.client_nom != 'UNKNOWN'
                       THEN CONCAT(c.client_nom, ' ', IFNULL(c.client_prenom, ''))
                       ELSE NULL
                    END AS assure
                FROM sinistres s
                LEFT JOIN contrats ct ON s.num_contrat = ct.num_contrat
                LEFT JOIN clients  c  ON ct.id_client  = c.id_client
                ORDER BY s.date_survenance DESC
                LIMIT 200
            """)
            rows = cursor.fetchall()
        return jsonify(rows), 200
    except Exception as e:
        # En cas d'erreur de jointure, renvoie les sinistres sans assure
        try:
            with db.cursor() as cursor:
                cursor.execute("""
                    SELECT num_sinistre, date_survenance, statut_sinistre,
                           montant_sap, cause_exacte, indicateur_fraude,
                           lieu_sinistre_gov, NULL as assure
                    FROM sinistres
                    ORDER BY date_survenance DESC
                    LIMIT 200
                """)
                rows = cursor.fetchall()
            return jsonify(rows), 200
        except Exception as e2:
            return jsonify({'error': str(e2)}), 500
    finally:
        db.close()

@sinistres_bp.route('/api/sinistres/stats', methods=['GET'])
def get_sinistres_stats():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as total FROM sinistres")
            total = cursor.fetchone()['total']
            cursor.execute("SELECT COUNT(*) as total FROM sinistres WHERE indicateur_fraude = 1")
            suspects = cursor.fetchone()['total']
            cursor.execute("SELECT IFNULL(SUM(montant_sap),0) as total FROM sinistres")
            montant = cursor.fetchone()['total']
        return jsonify({
            'total': total,
            'suspects': suspects,
            'priorite_haute': suspects,
            'montant_total': float(montant)
        }), 200
    finally:
        db.close()

@sinistres_bp.route('/api/sinistres/types', methods=['GET'])
def get_sinistres_types():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT DISTINCT cause_exacte
                FROM sinistres
                WHERE cause_exacte IS NOT NULL
                ORDER BY cause_exacte
            """)
            types = [row['cause_exacte'] for row in cursor.fetchall()]
        return jsonify(types), 200
    finally:
        db.close()