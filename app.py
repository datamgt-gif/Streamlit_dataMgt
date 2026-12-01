import os # uniquement pour pouvoir charger l'image 
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# Configuration de la page
st.set_page_config(
    page_title="Investir dans la location courte durée à Montréal",
    layout="wide",
)

DOSSIER = os.path.dirname(os.path.abspath(__file__))
# Titre et image de Montréal

chemin_image = os.path.join(DOSSIER, "image_.jfif")
if os.path.exists(chemin_image):
    with st.sidebar:
        st.image(
            chemin_image,
            caption="Vue Montréal — Droits : Tony Tremblay",
            use_container_width=True,
        )




# Chargement des données
@st.cache_data
def charger_donnees():
    df_l = pd.read_parquet(os.path.join(DOSSIER, "listings_clean.parquet"))
    df_r = pd.read_parquet(os.path.join(DOSSIER, "reviews_clean.parquet"))
    return df_l, df_r


df_listing, df_review = charger_donnees()

# Titre et sous-titre
st.title("Investir dans la location courte durée à Montréal")
st.subheader("Analyse du marché, localisation et performance produit (Inside Airbnb — Montréal)")

# Calcul de la date de collecte depuis df_listing
if "last_scraped" in df_listing.columns and df_listing["last_scraped"].notna().any():
    date_collecte = pd.to_datetime(df_listing["last_scraped"]).max().strftime("%d/%m/%Y")
else:
    date_collecte = "14/09/2026"

# Affichage en deux cartes st.metric côte à côte
col_source, col_date, _ = st.columns([2.2, 1.5, 2.3])
with col_source:
    st.markdown("*Source :* **Inside Airbnb — Montréal**")
with col_date:
    st.markdown(f"*Date de collecte :* **{date_collecte}**")


# Garder uniquement Montréal (exclure les villes liées)
for col in df_listing.columns:
    if col.lower().replace("-", "_").replace(" ", "_") == "ville_liee":
        valeurs_vraies = ["true", "vrai", "1", "yes", "oui"]
        masque = ~df_listing[col].astype(str).str.strip().str.lower().isin(valeurs_vraies)
        df_listing = df_listing[masque].copy()
        break

# Nom de la colonne du revenu estimé
if "estimated_revenue_1365d" in df_listing.columns:
    col_rev = "estimated_revenue_1365d"
else:
    col_rev = "estimated_revenue_l365d"

# Création de quelques colonnes utiles si elles n'existent pas déjà
if "annonce_active" not in df_listing.columns:
    df_listing["annonce_active"] = (df_listing["number_of_reviews_ltm"] > 0) & (
        df_listing["price"].notna()
    )


def classer_hote(nb):
    if pd.isna(nb):
        return "Inconnu"
    elif nb == 1:
        return "Particulier (1 annonce)"
    elif nb <= 5:
        return "Petit multi (2 à 5)"
    else:
        return "Professionnel (6 et +)"


if "calculated_host_listings_count" in df_listing.columns:
    if "type_hote" not in df_listing.columns:
        df_listing["type_hote"] = df_listing["calculated_host_listings_count"].apply(classer_hote)
    if "hote_multi" not in df_listing.columns:
        df_listing["hote_multi"] = df_listing["calculated_host_listings_count"] >= 2

if "duree_vs_seuil" not in df_listing.columns and "minimum_nights" in df_listing.columns:
    df_listing["duree_vs_seuil"] = np.where(
        df_listing["minimum_nights"] <= 31,
        "Courte durée (31 nuits ou moins)",
        "Moyenne durée (32 nuits et plus)",
    )


def classer_licence(val):
    texte = str(val)
    if pd.isna(val) or texte.strip() in ["", "Missing", "nan", "None"]:
        return "Sans numéro"
    if "Quebec" in texte and "Montreal" in texte:
        return "Numéro Québec + Montréal"
    if "Quebec" in texte:
        return "Numéro Québec seulement"
    return "Numéro Montréal seulement"


if "statut_licence" not in df_listing.columns and "license" in df_listing.columns:
    df_listing["statut_licence"] = df_listing["license"].apply(classer_licence)

# Filtres dans la barre latérale
st.sidebar.header("Filtres d'exploration")

quartiers = sorted(df_listing["neighbourhood_cleansed"].dropna().unique())
quartier_choisi = st.sidebar.selectbox("Arrondissements / territoires", ["Tous"] + quartiers)

types_logement = sorted(df_listing["room_type"].dropna().unique())
types_choisis = st.sidebar.multiselect("Type de logement", types_logement, default=types_logement)

prix_min = int(df_listing["price"].dropna().min())
prix_max = int(df_listing["price"].dropna().max())
plage_prix = st.sidebar.slider(
    "Plage de prix par nuit ($ CAD)",
    min_value=prix_min,
    max_value=prix_max,
    value=(prix_min, prix_max),
)

multi_hotes_only = st.sidebar.checkbox("Hôtes multi-annonces uniquement")

st.sidebar.caption("* Données Inside Airbnb pour Montréal (villes liées exclues).")

# Application des filtres
df_filtre = df_listing.copy()
if quartier_choisi != "Tous":
    df_filtre = df_filtre[df_filtre["neighbourhood_cleansed"] == quartier_choisi]
if types_choisis:
    df_filtre = df_filtre[df_filtre["room_type"].isin(types_choisis)]
df_filtre = df_filtre[
    (df_filtre["price"] >= plage_prix[0]) & (df_filtre["price"] <= plage_prix[1])
]
if multi_hotes_only and "hote_multi" in df_filtre.columns:
    df_filtre = df_filtre[df_filtre["hote_multi"].astype(bool)]

# Menu à 3 boutons en haut
if "page_active" not in st.session_state:
    st.session_state.page_active = "Le marché"

pages = [
    ("Le marché", "1. Le marché"),
    ("Où investir", "2. Où investir"),
    ("Quel produit", "3. Quel produit"),
]

cols = st.columns(3)
for i, (nom_page, texte_bouton) in enumerate(pages):
    est_actif = st.session_state.page_active == nom_page
    with cols[i]:
        if st.button(
            texte_bouton,
            key=f"btn_{nom_page}",
            type="primary" if est_actif else "secondary",
            use_container_width=True,
        ):
            st.session_state.page_active = nom_page
            st.rerun()

page = st.session_state.page_active
st.markdown("---")


# ==========================================
# PAGE 1 : LE MARCHÉ
# ==========================================
if page == "Le marché":
    st.header("1. Le marché")

    nb_total = len(df_listing)
    actives = df_filtre[df_filtre["annonce_active"].astype(bool)].copy()
    nb_actives = len(actives)
    part_actives = (nb_actives / nb_total * 100) if nb_total > 0 else 0

    nb_hotes = actives["host_id"].nunique() if len(actives) > 0 and "host_id" in actives.columns else 0
    nb_top10 = max(1, int(np.ceil(nb_hotes * 0.10))) if nb_hotes > 0 else 0

    if len(actives) > 0 and "hote_multi" in actives.columns:
        part_multi_ann = actives["hote_multi"].astype(bool).mean() * 100
    else:
        part_multi_ann = 0

    if len(actives) > 0 and col_rev in actives.columns and actives[col_rev].sum() > 0:
        rev_total = actives[col_rev].sum()
        masque_multi = actives["hote_multi"].astype(bool)
        part_multi_rev = actives.loc[masque_multi, col_rev].sum() / rev_total * 100

        par_hote = (
            actives.groupby("host_id")
            .agg(nb_ann=("id", "count"), rev=(col_rev, "sum"))
            .sort_values("rev", ascending=False)
        )
        top10 = par_hote.head(nb_top10)
        part_top10_ann = top10["nb_ann"].sum() / par_hote["nb_ann"].sum() * 100
        part_top10_rev = top10["rev"].sum() / rev_total * 100
    else:
        part_multi_rev = 0
        part_top10_ann = 0
        part_top10_rev = 0
    c1, c2, c3 = st.columns(3)

    with c1.container(border=True):
        st.markdown("### **Annonces actives**")
        st.metric(label="Annonces actives",value=f"{nb_actives} / {nb_total}",delta=f"{part_actives:.1f} %",delta_arrow="off",label_visibility="collapsed",
        )

    with c2.container(border=True):
        st.markdown("### **Hôtes actifs**")
        st.metric(label="Hôtes actifs",value=f"{nb_hotes}",delta=f"Top 10 % : {nb_top10} hôtes",delta_arrow="off",label_visibility="collapsed",)

    with c3.container(border=True):
        st.markdown("### **Hôtes multi-annonce**")
        st.metric(label="Hôtes multi-annonce",value=f"{part_multi_ann:.1f} %",delta=f"{part_multi_rev:.1f} % du revenu",delta_arrow="off",label_visibility="collapsed",
        )
    

    c4, c5 = st.columns(2)
    with c4.container(border=True):
        st.markdown("### **Revenu capté par le top 10 % hôtes**")
        st.metric("Revenu capté par le top 10 % hôtes", f"{part_top10_rev:.1f} %",label_visibility="collapsed", )
    with c5.container(border=True):
        st.markdown("### **Annonces détenues par le top 10 % hôtes**")
        st.metric("Annonces détenues par le top 10 % hôtes", f"{part_top10_ann:.1f} %",label_visibility="collapsed")

    g1, g2 = st.columns(2)

    with g1:
        if len(actives) > 0 and "type_hote" in actives.columns and col_rev in actives.columns:
            df_grp = actives.groupby("type_hote", as_index=False).agg(
                nb_annonces=("id", "count"),
                revenu=(col_rev, "sum"),
            )
            df_grp["Part annonces (%)"] = (df_grp["nb_annonces"] / df_grp["nb_annonces"].sum() * 100).round(1)
            df_grp["Part revenu (%)"] = (df_grp["revenu"] / df_grp["revenu"].sum() * 100).round(1)

            df_long = df_grp.melt(
                id_vars=["type_hote"],
                value_vars=["Part annonces (%)", "Part revenu (%)"],
                var_name="Métrique",
                value_name="Pourcentage",
            )
            fig_hote = px.bar(
                df_long,
                x="type_hote",
                y="Pourcentage",
                color="Métrique",
                barmode="group",
                text="Pourcentage",
                title="Part des annonces et du revenu selon le type d'hôte",
                labels={"type_hote": "Type d'hôte", "Pourcentage": "%"},
            )
            fig_hote.update_traces(texttemplate="%{text:.1f} %", textposition="outside")
            st.plotly_chart(fig_hote, use_container_width=True)
        else:
            st.info("Aucune annonce active pour ce graphique.")

    with g2:
        col_id_rev = "listing_id" if "listing_id" in df_review.columns else "id"
        ids_filtres = set(df_filtre["id"].dropna())
        df_rev_f = df_review[df_review[col_id_rev].isin(ids_filtres)].copy()
        df_rev_f["date"] = pd.to_datetime(df_rev_f["date"], errors="coerce")
        df_rev_f = df_rev_f.dropna(subset=["date"])

        # Filtrer uniquement du 01/09/2025 au 31/08/2026
        date_debut = pd.Timestamp("2025-09-01")
        date_fin = pd.Timestamp("2026-08-31 23:59:59")
        df_rev_f = df_rev_f[(df_rev_f["date"] >= date_debut) & (df_rev_f["date"] <= date_fin)]

        if len(df_rev_f) > 0:
            dernier_mois = df_rev_f["date"].max().to_period("M")
            mois_12 = pd.period_range(end=dernier_mois, periods=12, freq="M")
            counts = df_rev_f["date"].dt.to_period("M").value_counts().reindex(mois_12, fill_value=0)

            liste_mois = [str(m) for m in counts.index]

            df_saison = pd.DataFrame({
                "Mois": liste_mois,
                "Avis": counts.values,
                "Saison": [
                    "Été (juin-sept.)" if m.month in [6, 7, 8, 9] else "Autre"
                    for m in counts.index
                ],
            })
            fig_saison = px.bar(
                df_saison,
                x="Mois",
                y="Avis",
                color="Saison",
                category_orders={"Mois": liste_mois},
                title="Évolution des avis sur 12 mois",
            )
            st.plotly_chart(fig_saison, use_container_width=True)
        
        
# ==========================================
# PAGE 2 : OÙ INVESTIR
# ==========================================
elif page == "Où investir":
    st.header("2. Où investir")

    g1, g2 = st.columns(2)

    with g1:
        df_quartiers = (
            df_filtre[df_filtre["neighbourhood_cleansed"].notna()]
            .groupby("neighbourhood_cleansed", as_index=False)
            .agg(
                nb_annonces=("id", "count"),
                revenu_median=(col_rev, "median"),
            )
            .sort_values("revenu_median", ascending=False)
            .head(10)
        )
        if len(df_quartiers) > 0:
            fig_q = px.bar(
                df_quartiers.sort_values("revenu_median", ascending=True),
                x="revenu_median",
                y="neighbourhood_cleansed",
                orientation="h",
                color="nb_annonces",
                text="revenu_median",
                title="Top 10 quartiers (revenu annuel médian)",
                labels={
                    "revenu_median": "Revenu médian ($ CAD)",
                    "neighbourhood_cleansed": "Quartier",
                    "nb_annonces": "Nb annonces",
                },
            )
            fig_q.update_traces(texttemplate="%{text:,.0f} $", textposition="outside")
            st.plotly_chart(fig_q, use_container_width=True)

    with g2:
        if "duree_vs_seuil" in df_filtre.columns and "statut_licence" in df_filtre.columns and len(df_filtre) > 0:
            df_legal = (
                df_filtre.groupby(["duree_vs_seuil", "statut_licence"], as_index=False)
                .size()
                .rename(columns={"size": "nb_annonces"})
            )
            fig_legal = px.bar(
                df_legal,
                x="duree_vs_seuil",
                y="nb_annonces",
                color="statut_licence",
                barmode="stack",
                title="Durée minimale et statut de licence",
                labels={"duree_vs_seuil": "Durée", "nb_annonces": "Annonces"},
            )
            st.plotly_chart(fig_legal, use_container_width=True)

        df_carte_mtl = df_filtre[
        df_filtre["latitude"].notna()
        & df_filtre["longitude"].notna()
        & df_filtre[col_rev].notna()
        & (df_filtre[col_rev] > 0)
    ].copy()

    if len(df_carte_mtl) > 0:
        seuil_min = df_carte_mtl[col_rev].quantile(0.05)
        seuil_max = df_carte_mtl[col_rev].quantile(0.90)

        hover_cols = {
            col_rev: ":.0f",
            "latitude": False,
            "longitude": False,
        }
        if "price" in df_carte_mtl.columns:
            hover_cols["price"] = True
        if "accommodates" in df_carte_mtl.columns:
            hover_cols["accommodates"] = True

        fig_carte = px.scatter_map(
            df_carte_mtl,
            lat="latitude",
            lon="longitude",
            color=col_rev,
            color_continuous_scale="YlOrRd",
            range_color=[seuil_min, seuil_max],
            hover_name=(
                "neighbourhood_cleansed"
                if "neighbourhood_cleansed" in df_carte_mtl.columns
                else None
            ),
            hover_data=hover_cols,
            zoom=11.6,
            center={"lat": 45.5017, "lon": -73.5673},
            map_style="carto-positron",
            title="Annonces à Montréal selon le revenu annuel estimé ($ CAD)",
            labels={
                col_rev: "Revenu annuel estimé ($ CAD)",
                "price": "Prix / nuit ($ CAD)",
                "accommodates": "Capacité (pers.)",
            },
        )

        fig_carte.update_traces(marker={"size": 7, "opacity": 0.65})
        fig_carte.update_layout(height=1200)
        st.plotly_chart(fig_carte, use_container_width=True)
    else:
        st.info("Aucune annonce avec coordonnées et revenu positif sur ce filtre.")
    
    

# ==========================================
# PAGE 3 : QUEL PRODUIT
# ==========================================
elif page == "Quel produit":
    st.header("3. Quel produit")

    if len(df_filtre) == 0:
        st.info("Aucune annonce ne correspond aux filtres.")
    else:
        prix_med = df_filtre["price"].median()
        rev_med = df_filtre[col_rev].median() if col_rev in df_filtre.columns else np.nan

        if "estimated_occupancy_l365d" in df_filtre.columns:
            occ = pd.to_numeric(df_filtre["estimated_occupancy_l365d"], errors="coerce")
            if occ.dropna().max() <= 1.0:
                occ = occ * 100
            occ = occ.clip(0, 100)
        elif "availability_365" in df_filtre.columns:
            occ = ((365 - pd.to_numeric(df_filtre["availability_365"], errors="coerce")) / 365 * 100).clip(0, 100)
        else:
            occ = None

        occ_med = occ.median() if occ is not None else np.nan

        m1, m2, m3 = st.columns(3)
        with m1.container(border=True):
            st.markdown("### **Prix médian / nuit**")
            st.metric("Prix médian / nuit",  f"{prix_med:,.0f} $" if pd.notna(prix_med) else "N/A",label_visibility="collapsed",)
        with m2.container(border=True):
            st.markdown("### **Revenu annuel médian**")
            st.metric("Revenu annuel médian",f"{rev_med:,.0f} $" if pd.notna(rev_med) else "N/A",label_visibility="collapsed",)
        with m3.container(border=True):
            st.markdown("### **Occupation médiane**")
            st.metric("Occupation médiane",f"{occ_med:.1f} %" if pd.notna(occ_med) else "N/A",label_visibility="collapsed")

        g1, g2 = st.columns(2)

        with g1:
            if occ is not None:
                df_arb = df_filtre.copy()
                df_arb["occ"] = occ
                df_arb = df_arb[df_arb["price"].notna() & df_arb["occ"].notna() & (df_arb["price"] > 0)]
                df_arb = df_arb[df_arb["price"] <= df_arb["price"].quantile(0.95)]

                df_arb["tranche_occ"] = pd.cut(
                    df_arb["occ"],
                    bins=[-1, 25, 50, 75, 100],
                    labels=["0–25 %", "25–50 %", "50–75 %", "75–100 %"],
                )
                df_tr = (
                    df_arb.groupby("tranche_occ", observed=False, as_index=False)
                    .agg(prix_median=("price", "median"), nb_annonces=("price", "count"))
                )
                fig_arb = px.bar(
                    df_tr,
                    x="tranche_occ",
                    y="prix_median",
                    color="nb_annonces",
                    color_continuous_scale="Turbo",
                    text="prix_median",
                    title="Prix médian par tranche d'occupation",
                    labels={"tranche_occ": "Occupation", "prix_median": "Prix / nuit ($ CAD)"},
                )
                fig_arb.update_traces(texttemplate="%{text:,.0f} $", textposition="outside")
                st.plotly_chart(fig_arb, use_container_width=True)

        with g2:
            if "amenities" in df_filtre.columns and col_rev in df_filtre.columns:
                equipements = {
                    "Climatisation": ["air conditioning"],
                    "Parking": ["parking"],
                    "Cuisine": ["kitchen"],
                    "Wifi": ["wifi"],
                    "Ascenseur": ["elevator"],
                    "Balcon / Patio": ["balcony", "patio"],
                }

                resultats = []
                texte_amenities = df_filtre["amenities"].astype(str).str.lower()

                for nom_eq, mots in equipements.items():
                    masque = pd.Series(False, index=df_filtre.index)
                    for mot in mots:
                        masque = masque | texte_amenities.str.contains(mot, regex=False)

                    rev_avec = df_filtre.loc[masque, col_rev].median()
                    rev_sans = df_filtre.loc[~masque, col_rev].median()

                    if masque.sum() >= 10 and pd.notna(rev_avec) and pd.notna(rev_sans) and rev_sans > 0:
                        ecart_pct = (rev_avec - rev_sans) / rev_sans * 100
                        resultats.append({"Équipement": nom_eq, "Écart (%)": round(ecart_pct, 1)})

                if resultats:
                    df_eq = pd.DataFrame(resultats).sort_values("Écart (%)", ascending=True)
                    fig_eq = px.bar(
                        df_eq,
                        x="Écart (%)",
                        y="Équipement",
                        orientation="h",
                        text="Écart (%)",
                        title="Écart de revenu médian avec équipement (%)",
                    )
                    fig_eq.update_traces(texttemplate="%{text:+.1f} %", textposition="outside")
                    st.plotly_chart(fig_eq, use_container_width=True)