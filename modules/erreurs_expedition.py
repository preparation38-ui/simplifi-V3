"""
Module : Erreurs sur Expédition
Gestion des erreurs commises lors des expéditions
"""

import streamlit as st
import pandas as pd
from datetime import datetime, date
from shared import persistence
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

# Liste des partenaires prédéfinis (même liste que module Attendus)
PARTENAIRES_PREDEFINIS = [
    "AGST DEVELOPPEMENT",
    "ASTERIA INTERNATIONAL",
    "BIVOUAK",
    "BLUE SKY WELL",
    "CA VA BARBER",
    "CDM",
    "COCCINELLE SAS",
    "EDITIONS OPTIMIST",
    "GP WORKERS",
    "INTELIMMED CONSULTING",
    "INTOM ART",
    "JEJUSKIN",
    "MADEMOISELLE SAINT GERMAIN",
    "OPS ECO INNOVATION",
    "RAMDAM SOCIAL",
    "UN BATTEMENT D'AILE",
    "WRSTL FRANCE"
]

# Liste des transporteurs
TRANSPORTEURS = [
    'DPD', 'Mondial Relay', 'Chronopost', 'Colissimo', 
    'Colis Privé', 'DHL', 'UPS', 'GLS', 'Autre'
]

def load_custom_partenaires():
    """Charge la liste des partenaires personnalisés"""
    data = persistence.load_module_data('erreurs_expedition_custom_partenaires')
    if data and 'partenaires' in data:
        return data['partenaires']
    return []

def save_custom_partenaires(partenaires_list):
    """Sauvegarde la liste des partenaires personnalisés"""
    return persistence.save_module_data('erreurs_expedition_custom_partenaires', {'partenaires': partenaires_list})

def add_custom_partenaire(partenaire_name):
    """Ajoute un nouveau partenaire personnalisé"""
    custom_partenaires = load_custom_partenaires()
    if partenaire_name not in custom_partenaires and partenaire_name not in PARTENAIRES_PREDEFINIS:
        custom_partenaires.append(partenaire_name)
        custom_partenaires.sort()  # Trier par ordre alphabétique
        save_custom_partenaires(custom_partenaires)
        return True
    return False

def get_all_partenaires():
    """Retourne la liste complète des partenaires (prédéfinis + personnalisés)"""
    custom_partenaires = load_custom_partenaires()
    all_partenaires = PARTENAIRES_PREDEFINIS + custom_partenaires
    return sorted(all_partenaires)

def load_data():
    """Charge les données des erreurs depuis la persistence"""
    data = persistence.load_module_data('erreurs_expedition')
    if data and 'df' in data:
        df = data['df']
        # Convertir les colonnes de dates si nécessaire
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date']).dt.date
        return df
    return pd.DataFrame(columns=[
        'Date', 'Partenaire', 'Num_Commande', 'Transporteur',
        'Picking', 'Packing', 'Transport', 'Montant_A_Charge', 'Notes', 'Timestamp'
    ])

def save_data(df):
    """Sauvegarde les données dans la persistence"""
    return persistence.save_module_data('erreurs_expedition', {'df': df})

def save_to_library(df):
    """
    Sauvegarde automatiquement dans la bibliothèque
    """
    if df is None or len(df) == 0:
        return False
    
    # Charger la bibliothèque
    library = persistence.load_library() or {}
    
    # Créer la clé de période (mois actuel)
    now = datetime.now()
    period_key = f"{now.year}_{now.month:02d}"
    
    # Initialiser la période si nécessaire
    if period_key not in library:
        library[period_key] = {}
    
    # Initialiser le type de fichier
    if 'erreurs_expedition' not in library[period_key]:
        library[period_key]['erreurs_expedition'] = []
    
    # Calculer statistiques
    nb_erreurs = len(df)
    nb_partenaires = df['Partenaire'].nunique() if len(df) > 0 else 0
    montant_total = df['Montant_A_Charge'].sum() if 'Montant_A_Charge' in df.columns else 0
    
    # Créer l'entrée avec les données
    entry = {
        'analyzed_at': now.strftime('%d/%m/%Y %H:%M:%S'),
        'nb_rows': nb_erreurs,
        'data': {
            'df': df.copy(),
            'nb_erreurs': nb_erreurs,
            'nb_partenaires': nb_partenaires,
            'montant_total': float(montant_total)
        },
        'partners': df['Partenaire'].unique().tolist() if len(df) > 0 else [],
        'period_year': now.year,
        'period_month': now.month
    }
    
    library[period_key]['erreurs_expedition'].append(entry)
    
    # Sauvegarder la bibliothèque
    return persistence.save_library(library)

def export_to_excel(df):
    """Exporte les données vers Excel"""
    output = BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # Préparer le DataFrame pour l'export
        df_export = df.copy()
        
        # Renommer les colonnes pour l'export
        df_export.columns = [
            'Date', 'Partenaire', 'N° Commande', 'Transporteur',
            'Picking', 'Packing', 'Transport', 'Montant à Charge (€)', 
            'Notes', 'Horodatage'
        ]
        
        df_export.to_excel(writer, sheet_name='Erreurs Expédition', index=False)
        
        # Formater
        workbook = writer.book
        worksheet = writer.sheets['Erreurs Expédition']
        
        # En-têtes en gras avec fond bleu
        for cell in worksheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Ajuster les largeurs de colonnes
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(cell.value)
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    output.seek(0)
    return output

def display_add_form():
    """Affiche le formulaire d'ajout d'erreur"""
    st.subheader("➕ Ajouter une Erreur d'Expédition")
    
    st.markdown("""
    Enregistrez les erreurs commises lors des expéditions pour améliorer vos processus.
    """)
    
    # Section ajout de partenaire personnalisé
    with st.expander("➕ Ajouter un nouveau partenaire"):
        col_add1, col_add2 = st.columns([3, 1])
        
        with col_add1:
            nouveau_partenaire = st.text_input(
                "Nom du nouveau partenaire",
                placeholder="Ex: NOUVEAU CLIENT SAS",
                key="nouveau_partenaire_input"
            )
        
        with col_add2:
            st.markdown("<br>", unsafe_allow_html=True)  # Espacement
            if st.button("➕ Ajouter", use_container_width=True, key="add_partenaire_btn"):
                if nouveau_partenaire:
                    if add_custom_partenaire(nouveau_partenaire):
                        st.success(f"✅ Partenaire '{nouveau_partenaire}' ajouté avec succès !")
                        st.rerun()
                    else:
                        st.error("❌ Ce partenaire existe déjà dans la liste")
                else:
                    st.error("❌ Veuillez saisir un nom de partenaire")
        
        # Afficher les partenaires personnalisés
        custom_partenaires = load_custom_partenaires()
        if custom_partenaires:
            st.caption(f"**Partenaires personnalisés ({len(custom_partenaires)})** : {', '.join(custom_partenaires)}")
    
    # Sélection des types d'erreur AVANT le formulaire
    st.markdown("---")
    st.markdown("### 🎯 Type d'erreur à prendre en charge")
    st.markdown("*Cliquez sur les boutons pour sélectionner/désélectionner*")
    
    # Initialiser les états dans session_state si nécessaire
    if 'erreur_picking' not in st.session_state:
        st.session_state.erreur_picking = False
    if 'erreur_packing' not in st.session_state:
        st.session_state.erreur_packing = False
    if 'erreur_transport' not in st.session_state:
        st.session_state.erreur_transport = False
    
    # Boutons pour picking/packing/transport
    col_pick, col_pack, col_trans = st.columns(3)
    
    with col_pick:
        picking_label = "✅ Picking" if st.session_state.erreur_picking else "🔍 Picking"
        picking_type = "primary" if st.session_state.erreur_picking else "secondary"
        if st.button(picking_label, type=picking_type, use_container_width=True, key="btn_picking"):
            st.session_state.erreur_picking = not st.session_state.erreur_picking
            st.rerun()
    
    with col_pack:
        packing_label = "✅ Packing" if st.session_state.erreur_packing else "📦 Packing"
        packing_type = "primary" if st.session_state.erreur_packing else "secondary"
        if st.button(packing_label, type=packing_type, use_container_width=True, key="btn_packing"):
            st.session_state.erreur_packing = not st.session_state.erreur_packing
            st.rerun()
    
    with col_trans:
        transport_label = "✅ Transport" if st.session_state.erreur_transport else "🚚 Transport"
        transport_type = "primary" if st.session_state.erreur_transport else "secondary"
        if st.button(transport_label, type=transport_type, use_container_width=True, key="btn_transport"):
            st.session_state.erreur_transport = not st.session_state.erreur_transport
            st.rerun()
    
    # Afficher les sélections
    selections = []
    if st.session_state.erreur_picking:
        selections.append("🔍 Picking")
    if st.session_state.erreur_packing:
        selections.append("📦 Packing")
    if st.session_state.erreur_transport:
        selections.append("🚚 Transport")
    
    if selections:
        st.success(f"**Sélectionné :** {' • '.join(selections)}")
    else:
        st.warning("⚠️ Veuillez sélectionner au moins un type d'erreur")
    
    st.markdown("---")
    st.markdown("### 📝 Informations de la Commande")
    
    with st.form("add_erreur_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            date_erreur = st.date_input(
                "Date de l'erreur *",
                value=date.today(),
                help="Date à laquelle l'erreur a été constatée"
            )
            
            # Utiliser la liste complète des partenaires
            all_partenaires = get_all_partenaires()
            partenaire = st.selectbox(
                "Partenaire *",
                options=all_partenaires,
                help="Sélectionnez le partenaire concerné"
            )
        
        with col2:
            num_commande = st.text_input(
                "Numéro de commande *",
                placeholder="Ex: CMD12345",
                help="Numéro de la commande concernée"
            )
            
            transporteur = st.selectbox(
                "Transporteur *",
                options=TRANSPORTEURS,
                help="Transporteur utilisé pour cette expédition"
            )
        
        montant = st.number_input(
            "Montant à charge (€)",
            min_value=0.0,
            value=0.0,
            step=0.01,
            help="Montant de l'erreur à prendre en charge"
        )
        
        notes = st.text_area(
            "Notes",
            placeholder="Détails supplémentaires sur l'erreur...",
            help="Informations complémentaires"
        )
        
        submitted = st.form_submit_button("✅ Enregistrer l'Erreur", type="primary", use_container_width=True)
        
        if submitted:
            # Récupérer les valeurs depuis session_state
            picking = st.session_state.erreur_picking
            packing = st.session_state.erreur_packing
            transport = st.session_state.erreur_transport
            
            # Validation
            if not num_commande:
                st.error("❌ Le numéro de commande est obligatoire")
                return
            
            if not (picking or packing or transport):
                st.error("❌ Veuillez sélectionner au moins un type d'erreur (Picking, Packing ou Transport)")
                return
            
            # Créer la nouvelle entrée
            nouvelle_erreur = {
                'Date': date_erreur,
                'Partenaire': partenaire,
                'Num_Commande': num_commande,
                'Transporteur': transporteur,
                'Picking': '✓' if picking else '',
                'Packing': '✓' if packing else '',
                'Transport': '✓' if transport else '',
                'Montant_A_Charge': montant,
                'Notes': notes,
                'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Charger les données existantes
            df = load_data()
            
            # Ajouter la nouvelle erreur
            df = pd.concat([df, pd.DataFrame([nouvelle_erreur])], ignore_index=True)
            
            # Sauvegarder
            save_data(df)
            
            # Sauvegarde automatique dans la bibliothèque
            save_to_library(df)
            
            # Réinitialiser les boutons de sélection
            st.session_state.erreur_picking = False
            st.session_state.erreur_packing = False
            st.session_state.erreur_transport = False
            
            st.success(f"""
            ✅ **Erreur enregistrée avec succès !**
            
            - Commande : {num_commande}
            - Partenaire : {partenaire}
            - Types : {', '.join([t for t, v in [('Picking', picking), ('Packing', packing), ('Transport', transport)] if v])}
            
            📚 Sauvegarde automatique effectuée dans la bibliothèque.
            """)
            st.rerun()

def display_consultation():
    """Affiche l'onglet de consultation"""
    st.subheader("📋 Consulter les Erreurs")
    
    df = load_data()
    
    if df.empty:
        st.info("ℹ️ Aucune erreur enregistrée. Ajoutez-en une dans l'onglet 'Ajouter'.")
        return
    
    # Statistiques globales
    st.markdown("### 📊 Statistiques Globales")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Erreurs", len(df))
    
    with col2:
        montant_total = df['Montant_A_Charge'].sum()
        st.metric("Montant Total", f"{montant_total:.2f} €")
    
    with col3:
        nb_partenaires = df['Partenaire'].nunique()
        st.metric("Partenaires", nb_partenaires)
    
    with col4:
        nb_transporteurs = df['Transporteur'].nunique()
        st.metric("Transporteurs", nb_transporteurs)
    
    # Filtres
    st.markdown("---")
    st.markdown("### 🔍 Filtres")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        partenaires_list = ['Tous'] + sorted(df['Partenaire'].unique().tolist())
        filtre_partenaire = st.selectbox("Partenaire", partenaires_list)
    
    with col2:
        transporteurs_list = ['Tous'] + sorted(df['Transporteur'].unique().tolist())
        filtre_transporteur = st.selectbox("Transporteur", transporteurs_list)
    
    with col3:
        filtre_picking = st.checkbox("Uniquement Picking")
    
    with col4:
        filtre_packing = st.checkbox("Uniquement Packing")
    
    # Appliquer les filtres
    df_filtered = df.copy()
    
    if filtre_partenaire != 'Tous':
        df_filtered = df_filtered[df_filtered['Partenaire'] == filtre_partenaire]
    
    if filtre_transporteur != 'Tous':
        df_filtered = df_filtered[df_filtered['Transporteur'] == filtre_transporteur]
    
    if filtre_picking:
        df_filtered = df_filtered[df_filtered['Picking'] == '✓']
    
    if filtre_packing:
        df_filtered = df_filtered[df_filtered['Packing'] == '✓']
    
    # Afficher le tableau
    st.markdown("---")
    st.markdown(f"### 📊 Résultats ({len(df_filtered)} erreur(s))")
    
    if df_filtered.empty:
        st.warning("⚠️ Aucune erreur ne correspond aux filtres sélectionnés")
    else:
        # Préparer l'affichage
        df_display = df_filtered.copy()
        df_display['Date'] = pd.to_datetime(df_display['Date']).dt.strftime('%d/%m/%Y')
        
        st.dataframe(
            df_display[['Date', 'Partenaire', 'Num_Commande', 'Transporteur', 
                       'Picking', 'Packing', 'Transport', 'Montant_A_Charge', 'Notes']],
            use_container_width=True,
            hide_index=True
        )
        
        # Statistiques filtrées
        st.markdown("#### 📈 Statistiques Filtrées")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            nb_picking = len(df_filtered[df_filtered['Picking'] == '✓'])
            st.metric("Erreurs Picking", nb_picking)
        
        with col2:
            nb_packing = len(df_filtered[df_filtered['Packing'] == '✓'])
            st.metric("Erreurs Packing", nb_packing)
        
        with col3:
            nb_transport = len(df_filtered[df_filtered['Transport'] == '✓'])
            st.metric("Erreurs Transport", nb_transport)

def display_gerer():
    """Affiche l'onglet de gestion"""
    st.subheader("✏️ Gérer les Erreurs")
    
    df = load_data()
    
    if df.empty:
        st.info("ℹ️ Aucune erreur à gérer. Ajoutez-en une dans l'onglet 'Ajouter'.")
        return
    
    st.markdown("""
    ### 📊 Tableau de Gestion
    
    **Instructions :**
    - ✏️ **Modifier** : Cliquez sur une cellule pour éditer directement
    - 🗑️ **Supprimer** : Entrez les numéros de lignes à supprimer
    - 💾 **Sauvegarder** : Enregistrez vos modifications
    """)
    
    # Préparer les données pour l'édition
    df_edit = df.copy()
    
    # Convertir Date en string pour affichage
    df_edit['Date'] = pd.to_datetime(df_edit['Date']).dt.strftime('%Y-%m-%d')
    
    # Convertir les checkmarks en Oui/Non
    df_edit['Picking'] = df_edit['Picking'].apply(lambda x: 'Oui' if x == '✓' else 'Non')
    df_edit['Packing'] = df_edit['Packing'].apply(lambda x: 'Oui' if x == '✓' else 'Non')
    df_edit['Transport'] = df_edit['Transport'].apply(lambda x: 'Oui' if x == '✓' else 'Non')
    
    # Configuration des colonnes (types simples)
    column_config = {
        'Date': st.column_config.TextColumn(
            'Date',
            help='Date de l\'erreur (AAAA-MM-JJ)'
        ),
        'Partenaire': st.column_config.SelectboxColumn(
            'Partenaire',
            options=get_all_partenaires(),
            required=True
        ),
        'Num_Commande': st.column_config.TextColumn(
            'N° Commande',
            help='Numéro de commande'
        ),
        'Transporteur': st.column_config.SelectboxColumn(
            'Transporteur',
            options=TRANSPORTEURS,
            required=True
        ),
        'Picking': st.column_config.SelectboxColumn(
            'Picking',
            help='Erreur de picking',
            options=['Non', 'Oui'],
            required=True
        ),
        'Packing': st.column_config.SelectboxColumn(
            'Packing',
            help='Erreur de packing',
            options=['Non', 'Oui'],
            required=True
        ),
        'Transport': st.column_config.SelectboxColumn(
            'Transport',
            help='Erreur de transport',
            options=['Non', 'Oui'],
            required=True
        ),
        'Montant_A_Charge': st.column_config.NumberColumn(
            'Montant (€)',
            help='Montant à charge',
            format='%.2f €',
            min_value=0.0
        ),
        'Notes': st.column_config.TextColumn(
            'Notes',
            help='Notes complémentaires'
        )
    }
    
    # Afficher l'éditeur
    edited_result = st.data_editor(
        df_edit[['Date', 'Partenaire', 'Num_Commande', 'Transporteur', 'Picking', 'Packing', 
            'Transport', 'Montant_A_Charge', 'Notes']],
        use_container_width=True,
        hide_index=False,
        column_config=column_config,
        num_rows="fixed",
        key="erreurs_editor"
    )
    
    # Actions
    st.markdown("---")
    st.markdown("### ⚙️ Actions")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        if st.button("💾 Sauvegarder Modifications", type="primary", use_container_width=True):
            # Reconvertir les Oui/Non en checkmarks
            edited_result['Picking'] = edited_result['Picking'].apply(lambda x: '✓' if x == 'Oui' else '')
            edited_result['Packing'] = edited_result['Packing'].apply(lambda x: '✓' if x == 'Oui' else '')
            edited_result['Transport'] = edited_result['Transport'].apply(lambda x: '✓' if x == 'Oui' else '')
            
            # Remettre la colonne Timestamp depuis le df original
            edited_result['Timestamp'] = df['Timestamp'].values
            
            # Sauvegarder
            save_data(edited_result)
            
            # Sauvegarde automatique dans la bibliothèque
            save_to_library(edited_result)
            
            st.success("✅ Modifications sauvegardées et archivées dans la bibliothèque !")
            st.rerun()
    
    # Section suppression avec formulaire
    st.markdown("---")
    st.markdown("### 🗑️ Supprimer des Lignes")
    
    with st.form("delete_erreurs_form"):
        st.markdown("""
        **Instructions :**
        - La première ligne du tableau = ligne 0
        - Pour supprimer plusieurs lignes, séparez par des virgules (ex: 0,2,5)
        """)
        
        lignes_a_supprimer = st.text_input(
            "Numéros de lignes à supprimer",
            placeholder="Ex: 0,2,5",
            help="Entrez les numéros de lignes séparés par des virgules"
        )
        
        col_del1, col_del2, col_del3 = st.columns([2, 1, 1])
        
        with col_del2:
            submit_delete = st.form_submit_button("🗑️ Supprimer", type="secondary", use_container_width=True)
        
        if submit_delete and lignes_a_supprimer:
            try:
                # Parser les indices
                indices = [int(x.strip()) for x in lignes_a_supprimer.split(',') if x.strip()]
                indices_valides = [i for i in indices if 0 <= i < len(df)]
                
                if indices_valides:
                    # Supprimer les lignes
                    df_updated = df.drop(indices_valides).reset_index(drop=True)
                    save_data(df_updated)
                    
                    # Sauvegarde automatique dans la bibliothèque
                    save_to_library(df_updated)
                    
                    st.success(f"✅ {len(indices_valides)} ligne(s) supprimée(s) avec succès !")
                    st.balloons()
                    st.rerun()
                else:
                    st.error("❌ Aucun indice valide trouvé dans votre saisie")
            except ValueError:
                st.error("❌ Format invalide. Utilisez uniquement des nombres séparés par des virgules (ex: 0,2,5)")
        elif submit_delete and not lignes_a_supprimer:
            st.warning("⚠️ Veuillez saisir au moins un numéro de ligne")

def display_export():
    """Affiche l'onglet d'export"""
    st.subheader("📥 Exporter les Données")
    
    df = load_data()
    
    if df.empty:
        st.info("ℹ️ Aucune donnée à exporter")
        return
    
    st.markdown(f"""
    ### 📊 Données Disponibles
    
    - **{len(df)}** erreur(s) enregistrée(s)
    - **{df['Partenaire'].nunique()}** partenaire(s)
    - **{df['Montant_A_Charge'].sum():.2f} €** au total
    """)
    
    # Bouton d'export
    excel_file = export_to_excel(df)
    
    filename = f"erreurs_expedition_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    st.download_button(
        label="📥 Télécharger Excel",
        data=excel_file,
        file_name=filename,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )
    
    st.success("✅ Cliquez sur le bouton ci-dessus pour télécharger vos données")

def run():
    """Point d'entrée du module"""
    
    # En-tête
    col1, col2 = st.columns([4, 1])
    with col1:
        st.title("🚨 Erreurs sur Expédition")
        st.markdown("**Suivi et analyse des erreurs d'expédition**")
    with col2:
        if st.button("🏠 Accueil", use_container_width=True, key="erreurs_expedition_home"):
            st.session_state.current_module = None
            st.rerun()
    
    st.markdown("---")
    
    # Message si données chargées depuis bibliothèque
    if st.session_state.get('erreurs_expedition_data_loaded'):
        st.success("✅ Données chargées depuis la bibliothèque")
        del st.session_state.erreurs_expedition_data_loaded
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "➕ Ajouter Erreur",
        "📋 Consulter",
        "✏️ Gérer",
        "📥 Exporter"
    ])
    
    with tab1:
        display_add_form()
    
    with tab2:
        display_consultation()
    
    with tab3:
        display_gerer()
    
    with tab4:
        display_export()

if __name__ == "__main__":
    run()
