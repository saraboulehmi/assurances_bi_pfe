from flask import Blueprint, jsonify
import pymysql
from config.config import Config

climatique_bp = Blueprint('climatique', __name__)

def get_db():
    return pymysql.connect(
        host=Config.DB_HOST, user=Config.DB_USER,
        password=Config.DB_PASSWORD, database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

@climatique_bp.route('/api/climatique/stats', methods=['GET'])
def get_climatique_stats():
    db = get_db()
    try:
        with db.cursor() as cursor:
            # Exposition totale = somme valeurs assurées en zone inondable
            cursor.execute("""
                SELECT IFNULL(SUM(ah.valeur_immeuble + IFNULL(ah.valeur_mobilier,0)),0) as exposition
                FROM assurances_habitations ah WHERE ah.zone_inondable = 1
            """)
            exposition = cursor.fetchone()['exposition']

            # Sinistres liés aux catnat
            cursor.execute("SELECT COUNT(*) as total FROM sinistres WHERE id_catnat IS NOT NULL")
            sinistres_climat = cursor.fetchone()['total']

            # Zones à risque = gouvernorats avec risque inondation
            cursor.execute("""
                SELECT COUNT(DISTINCT gouvernorat) as total FROM donnees_climatiques
                WHERE risque_inondation = 1 OR risque_vague_chaleur = 1
            """)
            zones_risque = cursor.fetchone()['total']

            # Indice risque moyen = moyenne précipitations
            cursor.execute("SELECT IFNULL(AVG(precipitation_mm),0) as indice FROM donnees_climatiques")
            indice = cursor.fetchone()['indice']

        return jsonify({
            'exposition_totale': float(exposition),
            'sinistres_climatiques': sinistres_climat,
            'zones_risque_eleve': zones_risque,
            'indice_risque_moyen': round(float(indice), 1)
        }), 200
    finally:
        db.close()

@climatique_bp.route('/api/climatique/catastrophes', methods=['GET'])
def get_catastrophes():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT DATE_FORMAT(date_survenance,'%Y-%m') as mois,
                       COUNT(*) as nb_evenements,
                       IFNULL(SUM(cout_total_estime),0) as cout_total
                FROM catastrophes_naturelles
                WHERE date_survenance >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
                GROUP BY mois ORDER BY mois
            """)
            return jsonify(cursor.fetchall()), 200
    finally:
        db.close()

@climatique_bp.route('/api/climatique/zones', methods=['GET'])
def get_zones_risque():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT gouvernorat,
                       SUM(risque_inondation) as nb_inondation,
                       SUM(risque_vague_chaleur) as nb_chaleur,
                       AVG(precipitation_mm) as precipitation_moy,
                       COUNT(*) as nb_jours
                FROM donnees_climatiques
                GROUP BY gouvernorat
                ORDER BY (SUM(risque_inondation)+SUM(risque_vague_chaleur)) DESC
                LIMIT 10
            """)
            return jsonify(cursor.fetchall()), 200
    finally:
        db.close()