from flask import Blueprint, jsonify
import pymysql
from config.config import Config

admin_bp = Blueprint('admin', __name__)

# Utilisateurs statiques (pas dans la BDD)
USERS_ADMIN = [
    {'id': 1, 'nom': 'Molka & Sarra', 'email': 'admin@assurance.com',
     'role': 'Administrateur', 'statut': 'Actif', 'derniere_connexion': 'Aujourd\'hui'},
    {'id': 2, 'nom': 'Responsable Agence', 'email': 'responsableagence@assurance.com',
     'role': 'Responsable Agence', 'statut': 'Actif', 'derniere_connexion': 'Hier'},
    {'id': 3, 'nom': 'Responsable Siège', 'email': 'responsablesiege@assurance.com',
     'role': 'Responsable Siège', 'statut': 'Actif', 'derniere_connexion': 'Il y a 2 jours'},
]

def get_db():
    return pymysql.connect(
        host=Config.DB_HOST, user=Config.DB_USER,
        password=Config.DB_PASSWORD, database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

@admin_bp.route('/api/admin/users', methods=['GET'])
def get_users():
    return jsonify(USERS_ADMIN), 200

@admin_bp.route('/api/admin/system-stats', methods=['GET'])
def get_system_stats():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as total FROM clients")
            clients = cursor.fetchone()['total']
            cursor.execute("SELECT COUNT(*) as total FROM contrats")
            contrats = cursor.fetchone()['total']
            cursor.execute("SELECT COUNT(*) as total FROM sinistres")
            sinistres = cursor.fetchone()['total']
            cursor.execute("SELECT COUNT(*) as total FROM agences")
            agences = cursor.fetchone()['total']
        return jsonify({
            'nb_clients': clients,
            'nb_contrats': contrats,
            'nb_sinistres': sinistres,
            'nb_agences': agences
        }), 200
    finally:
        db.close()