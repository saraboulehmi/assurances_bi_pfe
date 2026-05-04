from flask import Blueprint, jsonify
import pymysql
from config.config import Config

fraudes_bp = Blueprint('fraudes', __name__)

def get_db():
    return pymysql.connect(
        host=Config.DB_HOST, user=Config.DB_USER,
        password=Config.DB_PASSWORD, database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

@fraudes_bp.route('/api/fraudes/stats', methods=['GET'])
def get_fraudes_stats():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as total FROM fraudes")
            total = cursor.fetchone()['total']

            cursor.execute("SELECT IFNULL(SUM(montant_sauvegarde),0) as total FROM fraudes WHERE statut_validation = 'Validee'")
            montant = cursor.fetchone()['total']

            cursor.execute("SELECT COUNT(*) as total FROM fraudes WHERE statut_validation = 'Validee'")
            validees = cursor.fetchone()['total']

            cursor.execute("SELECT COUNT(DISTINCT type_fraude) as total FROM fraudes WHERE type_fraude IS NOT NULL")
            reseaux = cursor.fetchone()['total']

        taux = round((validees / total * 100), 1) if total > 0 else 0
        return jsonify({
            'total_fraudes': total,
            'montant_economise': float(montant),
            'taux_detection': taux,
            'reseaux_identifies': reseaux
        }), 200
    finally:
        db.close()

@fraudes_bp.route('/api/fraudes/tendance', methods=['GET'])
def get_fraudes_tendance():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT DATE_FORMAT(date_declenchement,'%Y-%m') as mois,
                       COUNT(*) as nb_detectees,
                       SUM(CASE WHEN statut_validation='Validee' THEN 1 ELSE 0 END) as nb_confirmees
                FROM fraudes
                WHERE date_declenchement >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
                GROUP BY mois ORDER BY mois
            """)
            return jsonify(cursor.fetchall()), 200
    finally:
        db.close()

@fraudes_bp.route('/api/fraudes/types', methods=['GET'])
def get_fraudes_types():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT IFNULL(type_fraude,'Non classifié') as type_fraude,
                       COUNT(*) as total
                FROM fraudes
                GROUP BY type_fraude ORDER BY total DESC LIMIT 6
            """)
            return jsonify(cursor.fetchall()), 200
    finally:
        db.close()

@fraudes_bp.route('/api/fraudes/zones', methods=['GET'])
def get_fraudes_zones():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT s.lieu_sinistre_gov as gouvernorat,
                       COUNT(*) as nb_cas,
                       IFNULL(SUM(f.montant_sauvegarde),0) as montant_total
                FROM fraudes f
                JOIN sinistres s ON f.num_sinistre = s.num_sinistre
                WHERE s.lieu_sinistre_gov IS NOT NULL
                GROUP BY s.lieu_sinistre_gov ORDER BY nb_cas DESC LIMIT 8
            """)
            return jsonify(cursor.fetchall()), 200
    finally:
        db.close()

@fraudes_bp.route('/api/fraudes/surveillance', methods=['GET'])
def get_fraudes_surveillance():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT f.id_enquete, f.num_sinistre,
                       f.type_fraude, f.montant_sauvegarde,
                       f.statut_validation, f.score_fraude
                FROM fraudes f
                WHERE f.statut_validation = 'EN_ATTENTE'
                ORDER BY f.score_fraude DESC LIMIT 10
            """)
            return jsonify(cursor.fetchall()), 200
    finally:
        db.close()