DROP DATABASE IF EXISTS db_assurance_biat;
CREATE DATABASE db_assurance_biat CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE db_assurance_biat;
SET FOREIGN_KEY_CHECKS = 0;

CREATE TABLE agences (
    code_agence VARCHAR(20) PRIMARY KEY, agence_type_code VARCHAR(100), banque_code VARCHAR(20),
    nom_agence VARCHAR(100), tel_agence VARCHAR(100), nom_responsable VARCHAR(100),
    prenom_responsable VARCHAR(100), adresse_agence VARCHAR(255), region_agence VARCHAR(20),
    quota_auto INT, quota_hab INT, type_tarif VARCHAR(20), date_ouverture DATE,
    quota_louage INT, quota_mob INT, quota_taxi INT
) ENGINE=InnoDB;

CREATE TABLE produits (
    code_source VARCHAR(20), code_branche VARCHAR(20),
    code_produit VARCHAR(100) PRIMARY KEY, lib_produit VARCHAR(100), categorie_produit VARCHAR(20),
    prime_min DECIMAL(15,2), prime_max DECIMAL(15,2), franchise_standard DECIMAL(15,2),
    plafond_garantie DECIMAL(15,2), description VARCHAR(100), actif VARCHAR(10)
) ENGINE=InnoDB;

CREATE TABLE catastrophes_naturelles (
    id_catnat VARCHAR(20) PRIMARY KEY, type_evenement VARCHAR(100), date_survenance DATE,
    gouvernorat VARCHAR(100), delegation VARCHAR(100), intensite VARCHAR(20),
    nb_sinistres_generes INT, cout_total_estime DECIMAL(15,2), description_evenement VARCHAR(255)
) ENGINE=InnoDB;

CREATE TABLE clients (
    id_client INT PRIMARY KEY, client_code_source VARCHAR(20), client_qualification_code VARCHAR(20),
    canal_acquisition_code VARCHAR(100), client_statutcode VARCHAR(20), client_prof_code VARCHAR(100),
    client_rs VARCHAR(100), client_nom VARCHAR(100), client_prenom VARCHAR(20),
    client_date_naissance DATE, client_cin VARCHAR(20), client_nationalite VARCHAR(20),
    client_email VARCHAR(100), client_tel1 VARCHAR(100), client_gender VARCHAR(20),
    client_sit_fam_code VARCHAR(20), client_date_creation DATE, client_date_modif DATE,
    cumule_sinistre DECIMAL(15,2), cumule_prime DECIMAL(15,2), score_risque_client DECIMAL(15,2),
    code_agence VARCHAR(20), type_mouvement VARCHAR(100), code_validation VARCHAR(20),
    date_operation DATE, date_validation DATE, type_client VARCHAR(100),
    client_matricule_fiscale_num VARCHAR(100), admin_nom VARCHAR(20), admin_prenom VARCHAR(20),
    admin_email VARCHAR(100), admin_tel VARCHAR(100), admin_fax VARCHAR(100),
    statut_activite VARCHAR(20), type_piece_identite VARCHAR(20), num_passeport VARCHAR(20),
    CONSTRAINT fk_client_agence FOREIGN KEY (code_agence) REFERENCES agences(code_agence) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE contrats (
    num_contrat INT PRIMARY KEY, lib_contrat VARCHAR(100), id_client INT,
    date_effet DATE, date_expiration DATE, type_contrat VARCHAR(20),
    code_produit VARCHAR(100), prime_nette_annuelle DECIMAL(15,2), fonctionnement VARCHAR(100),
    code_agence VARCHAR(20),
    -- BUG FIX: date_resiliation etait DATE mais contient la valeur metier 'NON_RESILIE'
    -- => change en VARCHAR(50) pour accepter a la fois les dates et les valeurs metier
    date_resiliation VARCHAR(50),
    motif_resiliation VARCHAR(100),
    canal_distribution VARCHAR(100), cumule_prime DECIMAL(15,2), total_versement DECIMAL(15,2),
    montant_remuneration DECIMAL(15,2), type_mouvement VARCHAR(100), code_validation VARCHAR(20),
    date_operation DATE, date_validation DATE, classe_bonus_malus INT,
    coefficient_bonus_malus DECIMAL(15,2), statut_contrat VARCHAR(20), devise VARCHAR(20),
    CONSTRAINT fk_contrat_client  FOREIGN KEY (id_client)    REFERENCES clients(id_client)     ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_contrat_produit FOREIGN KEY (code_produit) REFERENCES produits(code_produit) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_contrat_agence  FOREIGN KEY (code_agence)  REFERENCES agences(code_agence)   ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE objets_assures (
    id_risque VARCHAR(100) PRIMARY KEY, type_risque VARCHAR(20), num_contrat INT,
    date_effet_risque DATE, date_expiration_risque DATE, valeur_assure DECIMAL(15,2), statut_risque VARCHAR(20),
    CONSTRAINT fk_objet_contrat FOREIGN KEY (num_contrat) REFERENCES contrats(num_contrat) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE assurances_automobiles (
    id_risque VARCHAR(100) PRIMARY KEY, immatriculation VARCHAR(100), marque VARCHAR(20),
    modele VARCHAR(100), annee_mise_circulation INT, usage_vehicule VARCHAR(100),
    puissance_fiscale INT, num_contrat INT, energie VARCHAR(20), num_chassis VARCHAR(100),
    couleur VARCHAR(20), valeur_neuf DECIMAL(15,2), valeur_venale DECIMAL(15,2),
    CONSTRAINT fk_auto_risque  FOREIGN KEY (id_risque)   REFERENCES objets_assures(id_risque) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_auto_contrat FOREIGN KEY (num_contrat) REFERENCES contrats(num_contrat)     ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE assurances_habitations (
    id_risque VARCHAR(100) PRIMARY KEY, type_logement VARCHAR(100), statut_occupant VARCHAR(100),
    surface_m2 DECIMAL(15,2), annee_construction INT, etage INT, moyen_protection VARCHAR(100),
    zone_inondable INT, num_contrat INT, gouvernorat_bien VARCHAR(100), delegation_bien VARCHAR(100),
    valeur_immeuble DECIMAL(15,2), valeur_mobilier DECIMAL(15,2),
    CONSTRAINT fk_hab_risque  FOREIGN KEY (id_risque)   REFERENCES objets_assures(id_risque) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_hab_contrat FOREIGN KEY (num_contrat) REFERENCES contrats(num_contrat)     ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE experts (
    id_expert VARCHAR(20) PRIMARY KEY, nom_expert VARCHAR(100), prenom_expert VARCHAR(20),
    specialite VARCHAR(20), code_agence VARCHAR(20), nb_dossiers_traites INT,
    delai_moyen_expertise_jours DECIMAL(15,2), num_agrement VARCHAR(100), date_expiration_agrement DATE,
    CONSTRAINT fk_expert_agence FOREIGN KEY (code_agence) REFERENCES agences(code_agence) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE sinistres (
    num_sinistre INT PRIMARY KEY, num_contrat INT, id_risque VARCHAR(100),
    date_ouverture DATE, date_survenance DATE, date_declaration DATE,
    cumule_reglement DECIMAL(15,2), cumule_retour DECIMAL(15,2), montant_sap DECIMAL(15,2),
    lieu_sinistre_gov VARCHAR(100), lieu_sinistre_deleg VARCHAR(100), cause_exacte VARCHAR(100),
    id_catnat VARCHAR(20), indicateur_fraude INT, degats_corporels INT,
    intervention_expert INT, id_expert VARCHAR(20), type_mouvement VARCHAR(100),
    code_validation VARCHAR(20), date_operation DATE, date_validation DATE,
    statut_sinistre VARCHAR(20), id_beneficiaire INT, delai_declaration_jours INT,
    CONSTRAINT fk_sinistre_contrat FOREIGN KEY (num_contrat) REFERENCES contrats(num_contrat)              ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_sinistre_expert  FOREIGN KEY (id_expert)   REFERENCES experts(id_expert)                 ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_sinistre_catnat  FOREIGN KEY (id_catnat)   REFERENCES catastrophes_naturelles(id_catnat) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_sinistre_risque  FOREIGN KEY (id_risque)   REFERENCES objets_assures(id_risque)          ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE clients_adresses (
    adresse_id VARCHAR(20) PRIMARY KEY, id_client INT, client_code_source VARCHAR(20),
    adresse_client VARCHAR(100), localisation_gov VARCHAR(100), localisation_delegation VARCHAR(100),
    type_mouvement VARCHAR(100), code_validation VARCHAR(20), date_operation DATE, date_validation DATE,
    CONSTRAINT fk_adresse_client FOREIGN KEY (id_client) REFERENCES clients(id_client) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE fraudes (
    id_enquete VARCHAR(20) PRIMARY KEY, num_sinistre INT, date_declenchement DATE,
    motif_suspicion VARCHAR(255), resultat_enquete VARCHAR(100), montant_sauvegarde DECIMAL(15,2),
    code_validation VARCHAR(20), date_validation DATE, score_fraude DECIMAL(15,2),
    type_fraude VARCHAR(100), date_detection DATE, statut_validation VARCHAR(100),
    CONSTRAINT fk_fraude_sinistre FOREIGN KEY (num_sinistre) REFERENCES sinistres(num_sinistre) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE donnees_climatiques (
    id_climat VARCHAR(20) PRIMARY KEY, gouvernorat VARCHAR(100), date DATE,
    temperature_max_c DECIMAL(15,2), temperature_min_c DECIMAL(15,2), precipitation_mm DECIMAL(15,2),
    vitesse_vent_kmh DECIMAL(15,2), humidite_pct DECIMAL(15,2),
    risque_inondation INT, risque_vague_chaleur INT, id_catnat VARCHAR(20),
    CONSTRAINT fk_climat_catnat FOREIGN KEY (id_catnat) REFERENCES catastrophes_naturelles(id_catnat) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE garanties (
    id_garantie INT PRIMARY KEY, num_contrat INT, id_risque VARCHAR(100),
    code_agence VARCHAR(20), id_client INT, code_garantie VARCHAR(100),
    libelle_garantie VARCHAR(255), valeur_assure DECIMAL(15,2), prime_nette_annuelle DECIMAL(15,2),
    franchise DECIMAL(15,2), plafond_indemnisation DECIMAL(15,2), type_mouvement VARCHAR(100),
    code_validation VARCHAR(20), date_operation DATE, date_validation DATE,
    date_debut_garantie DATE, date_fin_garantie DATE,
    CONSTRAINT fk_garantie_contrat FOREIGN KEY (num_contrat) REFERENCES contrats(num_contrat)     ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_garantie_risque  FOREIGN KEY (id_risque)   REFERENCES objets_assures(id_risque) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_garantie_client  FOREIGN KEY (id_client)   REFERENCES clients(id_client)        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE avenants (
    id_avenant VARCHAR(20) PRIMARY KEY, num_contrat INT, id_client INT,
    type_avenant VARCHAR(100), motif_avenant VARCHAR(100), date_effet_avenant DATE,
    date_validation_avenant DATE, nouvelle_prime_nette DECIMAL(15,2),
    code_validation VARCHAR(20), statut_avenant VARCHAR(20),
    CONSTRAINT fk_avenant_contrat FOREIGN KEY (num_contrat) REFERENCES contrats(num_contrat) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_avenant_client  FOREIGN KEY (id_client)   REFERENCES clients(id_client)   ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

SET FOREIGN_KEY_CHECKS = 1;