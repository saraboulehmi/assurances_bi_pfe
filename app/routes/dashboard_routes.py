from flask import Blueprint, jsonify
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

@dashboard_bp.route('/api/dashboard/stats', methods=['GET'])
def get_stats():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as total FROM sinistres WHERE statut_sinistre = 'En cours'")
            sinistres_en_cours = cursor.fetchone()

            cursor.execute("SELECT COUNT(*) as total FROM fraudes WHERE statut_validation = 'EN_ATTENTE'")
            fraudes_suspectes = cursor.fetchone()

            cursor.execute("SELECT SUM(montant_sap) as total FROM sinistres WHERE statut_sinistre = 'En cours'")
            montant_expose = cursor.fetchone()

            cursor.execute("SELECT COUNT(*) as total FROM sinistres")
            total_sinistres = cursor.fetchone()

            cursor.execute("SELECT COUNT(*) as total FROM sinistres WHERE statut_sinistre IN ('Cloture', 'Regle')")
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
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    DATE_FORMAT(date_survenance, '%Y-%m') as mois,
                    COUNT(*) as nb_sinistres,
                    SUM(montant_sap) as montant_total
                FROM sinistres
                WHERE date_survenance >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
                GROUP BY mois
                ORDER BY mois
            """)
            evolution = cursor.fetchall()
        return jsonify(evolution), 200
    finally:
        db.close()

@dashboard_bp.route('/api/dashboard/repartition', methods=['GET'])
def get_repartition():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT cause_exacte as type, COUNT(*) as total
                FROM sinistres
                GROUP BY cause_exacte
                ORDER BY total DESC
                LIMIT 10
            """)
            repartition = cursor.fetchall()
        return jsonify(repartition), 200
    finally:
        db.close()

@dashboard_bp.route('/api/dashboard/montants', methods=['GET'])
def get_montants():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    DATE_FORMAT(date_survenance, '%Y-%m') as mois,
                    SUM(montant_sap) as montant_total
                FROM sinistres
                WHERE date_survenance >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
                GROUP BY mois
                ORDER BY mois
            """)
            montants = cursor.fetchall()
        return jsonify(montants), 200
    finally:
        db.close()

@dashboard_bp.route('/api/dashboard/carte', methods=['GET'])
def get_carte():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT
                    lieu_sinistre_gov AS gouvernorat,
                    COUNT(*) AS nb_sinistres,
                    ROUND(AVG(montant_sap), 0) AS cout_moyen,
                    ROUND(SUM(indicateur_fraude) / COUNT(*) * 100, 2) AS taux_fraude
                FROM sinistres
                WHERE lieu_sinistre_gov IS NOT NULL
                  AND lieu_sinistre_gov != 'INCONNU'
                GROUP BY lieu_sinistre_gov
                ORDER BY nb_sinistres DESC
            """)
            rows = cursor.fetchall()
        return jsonify(rows), 200
    finally:
        db.close()