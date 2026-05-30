from flask import Blueprint, jsonify, request
import pymysql
from config.config import Config
from datetime import datetime
from app.routes.shared import LAST_LOGIN

auth_bp = Blueprint('auth', __name__)

def get_db():
    return pymysql.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

# ── Comptes fixes ────────────────────────────────────────────────────────────
COMPTES_FIXES = {
    'admin@assurance.com': {
        'password': 'demo123',
        'role': 'ADMINISTRATEUR',
        'nom': 'Administrateur',
        'code_agence': None,
        'nom_agence': None,
    },
    'responsablesiege@assurance.com': {
        'password': 'demo123',
        'role': 'RESPONSABLE_SIEGE',
        'nom': 'Responsable Siège',
        'code_agence': None,
        'nom_agence': None,
    },
}

# ── 25 comptes Responsables Agence ───────────────────────────────────────────
# Format mot de passe : biatXX (ex: biat01, biat02…)
COMPTES_AGENCES = {
    'agence.bizerte@assurance.com'     : {'code': 'BIAT01', 'nom': 'Agence Bizerte'},
    'agence.mateur@assurance.com'      : {'code': 'BIAT02', 'nom': 'Agence Mateur'},
    'agence.ariana@assurance.com'      : {'code': 'BIAT03', 'nom': 'Agence Ariana'},
    'agence.carthage@assurance.com'    : {'code': 'BIAT04', 'nom': 'Agence Carthage'},
    'agence.tunislag1@assurance.com'   : {'code': 'BIAT05', 'nom': 'Agence Tunis Lac 1'},
    'agence.tunislag2@assurance.com'   : {'code': 'BIAT06', 'nom': 'Agence Tunis Lac 2'},
    'agence.jeanjaures@assurance.com'  : {'code': 'BIAT07', 'nom': 'Agence Tunis Jean Jaures'},
    'agence.citekhadhra@assurance.com' : {'code': 'BIAT08', 'nom': 'Agence Tunis Cite el Khadhra'},
    'agence.megrine@assurance.com'     : {'code': 'BIAT09', 'nom': 'Agence Megrine'},
    'agence.benarous@assurance.com'    : {'code': 'BIAT10', 'nom': 'Agence Ben Arous Nouvelle Medina'},
    'agence.nabeul@assurance.com'      : {'code': 'BIAT11', 'nom': 'Agence Nabeul'},
    'agence.mrezga@assurance.com'      : {'code': 'BIAT12', 'nom': 'Agence Mrezga'},
    'agence.soussecentre@assurance.com': {'code': 'BIAT13', 'nom': 'Agence Sousse Centre'},
    'agence.soussekh@assurance.com'    : {'code': 'BIAT14', 'nom': 'Agence Sousse Khezama'},
    'agence.monastir@assurance.com'    : {'code': 'BIAT15', 'nom': 'Agence Monastir'},
    'agence.mahdia@assurance.com'      : {'code': 'BIAT16', 'nom': 'Agence Mahdia'},
    'agence.sfaxchaker@assurance.com'  : {'code': 'BIAT17', 'nom': 'Agence Sfax Chaker'},
    'agence.sfaxgremda@assurance.com'  : {'code': 'BIAT18', 'nom': 'Agence Sfax Gremda'},
    'agence.sfaxarwika@assurance.com'  : {'code': 'BIAT19', 'nom': 'Agence Sfax El Arwika'},
    'agence.gabes@assurance.com'       : {'code': 'BIAT20', 'nom': 'Agence Gabes'},
    'agence.djerba@assurance.com'      : {'code': 'BIAT21', 'nom': 'Agence Djerba Midoun'},
    'agence.centreexpsf@assurance.com' : {'code': 'BIAT22', 'nom': 'Centre Expertise Automobile Sfax Gremda'},
    'agence.centreexptl@assurance.com' : {'code': 'BIAT23', 'nom': 'Centre Expertise Automobile Tunis Lac'},
    'agence.soukra@assurance.com'      : {'code': 'BIAT24', 'nom': 'Agence Soukra'},
    'agence.sfaxcentre@assurance.com'  : {'code': 'BIAT25', 'nom': 'Agence Sfax Centre'},
}

def get_password_agence(code):
    """Génère le mot de passe à partir du code agence (BIAT01 → biat01)."""
    return code.lower()


@auth_bp.route('/api/auth/login', methods=['POST'])
def login():
    data     = request.get_json()
    email    = data.get('email', '').strip().lower()
    password = data.get('password', '')

    # ── Comptes fixes (admin + siège) ──────────────────────────────────────
    if email in COMPTES_FIXES:
        compte = COMPTES_FIXES[email]
        if compte['password'] == password:
            LAST_LOGIN[email] = datetime.now()
            return jsonify({
                'success'   : True,
                'user': {
                    'email'      : email,
                    'role'       : compte['role'],
                    'nom'        : compte['nom'],
                    'code_agence': None,
                    'nom_agence' : None,
                }
            }), 200
        return jsonify({'success': False, 'message': 'Email ou mot de passe incorrect'}), 401

    # ── Comptes Responsables Agence ─────────────────────────────────────────
    if email in COMPTES_AGENCES:
        agence = COMPTES_AGENCES[email]
        expected_pwd = get_password_agence(agence['code'])
        if password == expected_pwd:
            LAST_LOGIN[email] = datetime.now()
            return jsonify({
                'success': True,
                'user': {
                    'email'      : email,
                    'role'       : 'RESPONSABLE_AGENCE',
                    'nom'        : agence['nom'],
                    'code_agence': agence['code'],
                    'nom_agence' : agence['nom'],
                }
            }), 200
        return jsonify({'success': False, 'message': 'Email ou mot de passe incorrect'}), 401

    return jsonify({'success': False, 'message': 'Email ou mot de passe incorrect'}), 401