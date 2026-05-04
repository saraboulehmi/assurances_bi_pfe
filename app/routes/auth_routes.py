from flask import Blueprint, jsonify, request
import pymysql
from config.config import Config

auth_bp = Blueprint('auth', __name__)

def get_db():
    return pymysql.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

@auth_bp.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    # Comptes de démonstration (comme dans votre frontend)
    comptes = {
        'admin@assurance.com': {
            'password': 'demo123',
            'role': 'ADMINISTRATEUR',
            'nom': 'Molka & Sarra'
        },
        'responsableagence@assurance.com': {
            'password': 'demo123',
            'role': 'RESPONSABLE_AGENCE',
            'nom': 'Responsable Agence'
        },
        'responsablesiège@assurance.com': {
            'password': 'demo123',
            'role': 'RESPONSABLE_SIEGE',
            'nom': 'Responsable Siège'
        }
    }

    if email in comptes and comptes[email]['password'] == password:
        user = comptes[email]
        return jsonify({
            'success': True,
            'user': {
                'email': email,
                'role': user['role'],
                'nom': user['nom']
            }
        }), 200

    return jsonify({
        'success': False,
        'message': 'Email ou mot de passe incorrect'
    }), 401