from flask import Blueprint, jsonify
import pymysql
from config.config import Config
from datetime import datetime
from app.routes.shared import LAST_LOGIN

admin_bp = Blueprint('admin', __name__)

# ── Liste complète des utilisateurs (synchronisée avec auth_routes) ──────────
USERS_ADMIN = [
    {'id': 1,  'nom': 'Administrateur',                          'email': 'admin@assurance.com',                  'role': 'Administrateur',    'statut': 'Actif'},
    {'id': 2,  'nom': 'Responsable Siège',                       'email': 'responsablesiege@assurance.com',        'role': 'Responsable Siège', 'statut': 'Actif'},
    # 25 Responsables Agence
    {'id': 3,  'nom': 'Agence Bizerte',                          'email': 'agence.bizerte@assurance.com',          'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 4,  'nom': 'Agence Mateur',                           'email': 'agence.mateur@assurance.com',           'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 5,  'nom': 'Agence Ariana',                           'email': 'agence.ariana@assurance.com',           'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 6,  'nom': 'Agence Carthage',                         'email': 'agence.carthage@assurance.com',         'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 7,  'nom': 'Agence Tunis Lac 1',                      'email': 'agence.tunislag1@assurance.com',        'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 8,  'nom': 'Agence Tunis Lac 2',                      'email': 'agence.tunislag2@assurance.com',        'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 9,  'nom': 'Agence Tunis Jean Jaures',                'email': 'agence.jeanjaures@assurance.com',       'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 10, 'nom': 'Agence Tunis Cite el Khadhra',            'email': 'agence.citekhadhra@assurance.com',      'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 11, 'nom': 'Agence Megrine',                          'email': 'agence.megrine@assurance.com',          'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 12, 'nom': 'Agence Ben Arous Nouvelle Medina',        'email': 'agence.benarous@assurance.com',         'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 13, 'nom': 'Agence Nabeul',                           'email': 'agence.nabeul@assurance.com',           'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 14, 'nom': 'Agence Mrezga',                           'email': 'agence.mrezga@assurance.com',           'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 15, 'nom': 'Agence Sousse Centre',                    'email': 'agence.soussecentre@assurance.com',     'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 16, 'nom': 'Agence Sousse Khezama',                   'email': 'agence.soussekh@assurance.com',         'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 17, 'nom': 'Agence Monastir',                         'email': 'agence.monastir@assurance.com',         'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 18, 'nom': 'Agence Mahdia',                           'email': 'agence.mahdia@assurance.com',           'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 19, 'nom': 'Agence Sfax Chaker',                      'email': 'agence.sfaxchaker@assurance.com',       'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 20, 'nom': 'Agence Sfax Gremda',                      'email': 'agence.sfaxgremda@assurance.com',       'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 21, 'nom': 'Agence Sfax El Arwika',                   'email': 'agence.sfaxarwika@assurance.com',       'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 22, 'nom': 'Agence Gabes',                            'email': 'agence.gabes@assurance.com',            'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 23, 'nom': 'Agence Djerba Midoun',                    'email': 'agence.djerba@assurance.com',           'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 24, 'nom': 'Centre Expertise Automobile Sfax Gremda', 'email': 'agence.centreexpsf@assurance.com',      'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 25, 'nom': 'Centre Expertise Automobile Tunis Lac',   'email': 'agence.centreexptl@assurance.com',      'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 26, 'nom': 'Agence Soukra',                           'email': 'agence.soukra@assurance.com',           'role': 'Responsable Agence','statut': 'Actif'},
    {'id': 27, 'nom': 'Agence Sfax Centre',                      'email': 'agence.sfaxcentre@assurance.com',       'role': 'Responsable Agence','statut': 'Actif'},
]

def format_last_login(dt):
    if dt is None:
        return 'Jamais'
    now  = datetime.now()
    diff = now - dt
    if diff.days == 0:
        h = diff.seconds // 3600
        if h == 0:
            m = diff.seconds // 60
            return f'Il y a {m} min' if m > 0 else "À l'instant"
        return f'Il y a {h}h'
    elif diff.days == 1:
        return 'Hier'
    return f'Il y a {diff.days} jours'

def get_db():
    return pymysql.connect(
        host=Config.DB_HOST, user=Config.DB_USER,
        password=Config.DB_PASSWORD, database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

@admin_bp.route('/api/admin/users', methods=['GET'])
def get_users():
    result = []
    for u in USERS_ADMIN:
        result.append({
            **u,
            'derniere_connexion': format_last_login(LAST_LOGIN.get(u['email']))
        })
    return jsonify(result), 200

@admin_bp.route('/api/admin/system-stats', methods=['GET'])
def get_system_stats():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as total FROM clients")
            clients  = cursor.fetchone()['total']
            cursor.execute("SELECT COUNT(*) as total FROM contrats")
            contrats = cursor.fetchone()['total']
            cursor.execute("SELECT COUNT(*) as total FROM sinistres")
            sinistres = cursor.fetchone()['total']
            cursor.execute("SELECT COUNT(*) as total FROM agences")
            agences  = cursor.fetchone()['total']
        return jsonify({
            'nb_clients'  : clients,
            'nb_contrats' : contrats,
            'nb_sinistres': sinistres,
            'nb_agences'  : agences,
        }), 200
    finally:
        db.close()