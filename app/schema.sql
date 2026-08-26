PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS fournisseurs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE,
    region TEXT NOT NULL,
    delai_livraison_jours INTEGER NOT NULL,
    quantite_min_commande REAL NOT NULL DEFAULT 0,
    actif INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS produits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE,
    categorie TEXT NOT NULL,
    unite TEXT NOT NULL,
    stock_actuel REAL NOT NULL,
    demande_quotidienne REAL NOT NULL,
    seuil_reapprovisionnement INTEGER NOT NULL,
    perissable INTEGER NOT NULL DEFAULT 0,
    duree_conservation_jours INTEGER,
    fournisseur_id INTEGER NOT NULL,

    FOREIGN KEY (fournisseur_id) REFERENCES fournisseurs(id)
);

CREATE TABLE IF NOT EXISTS commandes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    produit_id INTEGER NOT NULL,
    fournisseur_id INTEGER NOT NULL,
    quantite REAL NOT NULL,
    date_commande TEXT NOT NULL,
    date_livraison_prevue TEXT NOT NULL,
    date_livraison_reelle TEXT,
    statut TEXT NOT NULL DEFAULT 'en_attente',

    FOREIGN KEY (produit_id) REFERENCES produits(id),
    FOREIGN KEY (fournisseur_id) REFERENCES fournisseurs(id)
);

CREATE TABLE IF NOT EXISTS demandes_reapprovisionnement (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    produit_id INTEGER NOT NULL,
    fournisseur_id INTEGER NOT NULL,
    quantite REAL NOT NULL,
    justification TEXT NOT NULL DEFAULT '',
    statut TEXT NOT NULL DEFAULT 'en_attente',
    date_creation TEXT NOT NULL,

    FOREIGN KEY (produit_id) REFERENCES produits(id),
    FOREIGN KEY (fournisseur_id) REFERENCES fournisseurs(id)
);

CREATE TABLE IF NOT EXISTS mouvements_stock (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    produit_id INTEGER NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('entree', 'sortie', 'perte', 'ajustement')),
    quantite REAL NOT NULL,
    motif TEXT NOT NULL DEFAULT '',
    date_mouvement TEXT NOT NULL,

    FOREIGN KEY (produit_id) REFERENCES produits(id)
);

CREATE INDEX IF NOT EXISTS idx_produits_fournisseur
    ON produits(fournisseur_id);

CREATE INDEX IF NOT EXISTS idx_commandes_statut
    ON commandes(statut, date_livraison_prevue);

CREATE INDEX IF NOT EXISTS idx_commandes_produit
    ON commandes(produit_id);

CREATE INDEX IF NOT EXISTS idx_mouvements_produit
    ON mouvements_stock(produit_id, date_mouvement);
