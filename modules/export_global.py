"""
Export Global - VERSION DEBUG AVEC RECHERCHE CIBLÉE
Cherche les numéros spécifiques fournis par l'utilisateur
"""

import streamlit as st
import pandas as pd
from io import BytesIO
from datetime import datetime

def get_df(data):
    """Extrait le DataFrame"""
    if isinstance(data, pd.DataFrame):
        return data
    if isinstance(data, dict):
        for key in ['df', 'detail', 'synthese', 'df_matched', 'df_with_taxes']:
            if key in data and isinstance(data[key], pd.DataFrame):
                return data[key]
    return None

def search_in_dataframe(df, search_terms, module_name):
    """Cherche des termes dans un DataFrame et affiche les résultats"""
    results = []
    
    for term in search_terms:
        st.markdown(f"### 🔍 Recherche de **{term}** dans {module_name}")
        
        found = False
        for col in df.columns:
            # Chercher dans chaque colonne
            matches = df[df[col].astype(str).str.contains(str(term), case=False, na=False)]
            
            if len(matches) > 0:
                found = True
                st.success(f"✅ Trouvé dans colonne **{col}** : {len(matches)} ligne(s)")
                
                for idx, row in matches.iterrows():
                    st.markdown(f"**Ligne {idx}** :")
                    
                    # Afficher toutes les colonnes de cette ligne
                    row_data = {}
                    for c in df.columns:
                        val = row[c]
                        if pd.notna(val) and str(val).strip():
                            row_data[c] = val
                    
                    # Afficher sous forme de tableau
                    st.dataframe(pd.DataFrame([row_data]), use_container_width=True)
                    
                    results.append({
                        'module': module_name,
                        'term': term,
                        'column': col,
                        'row': row_data
                    })
        
        if not found:
            st.warning(f"⚠️ **{term}** NON TROUVÉ dans {module_name}")
    
    return results

def run_export_interface():
    """Interface de recherche ciblée"""
    st.markdown("---")
    st.markdown("### 🔍 RECHERCHE CIBLÉE - Vos Numéros Spécifiques")
    
    st.warning("""
    **Recherche des numéros que vous avez fournis :**
    - Mondial Relay : #18140 (majoration 3.72€)
    - Chronopost : JEJU19120 (retour expéditeur 2€)
    - DPD : #49476 (supplément île/montagne 19.94€)
    - DHL : YTKDDJMAQ (25.2, 15.06, 24, 0.66, 65.92)
    """)
    
    # Numéros à chercher
    search_terms = {
        'Mondial Relay': ['18140'],
        'Chronopost': ['JEJU19120'],
        'DPD': ['49476'],
        'DHL': ['YTKDDJMAQ']
    }
    
    all_results = []
    
    # MONDIAL RELAY
    st.markdown("---")
    st.markdown("## 🔴 MONDIAL RELAY")
    if 'mondial_relay_data' in st.session_state and st.session_state.mondial_relay_data:
        df = get_df(st.session_state.mondial_relay_data)
        if df is not None and len(df) > 0:
            st.info(f"DataFrame trouvé : {len(df)} lignes, {len(df.columns)} colonnes")
            st.caption(f"Colonnes : {', '.join(list(df.columns))}")
            
            results = search_in_dataframe(df, search_terms['Mondial Relay'], "Mondial Relay")
            all_results.extend(results)
        else:
            st.error("❌ Aucun DataFrame Mondial Relay")
    else:
        st.error("❌ Mondial Relay : Aucune donnée dans session_state")
    
    # CHRONOPOST
    st.markdown("---")
    st.markdown("## 🔵 CHRONOPOST")
    if 'chronopost_data' in st.session_state and st.session_state.chronopost_data:
        df = get_df(st.session_state.chronopost_data)
        if df is not None and len(df) > 0:
            st.info(f"DataFrame trouvé : {len(df)} lignes, {len(df.columns)} colonnes")
            st.caption(f"Colonnes : {', '.join(list(df.columns))}")
            
            results = search_in_dataframe(df, search_terms['Chronopost'], "Chronopost")
            all_results.extend(results)
        else:
            st.error("❌ Aucun DataFrame Chronopost")
    else:
        st.error("❌ Chronopost : Aucune donnée dans session_state")
    
    # DPD
    st.markdown("---")
    st.markdown("## 🔴 DPD")
    if 'dpd_detail' in st.session_state and st.session_state.dpd_detail is not None:
        df = st.session_state.dpd_detail
        st.info(f"DataFrame dpd_detail trouvé : {len(df)} lignes, {len(df.columns)} colonnes")
        st.caption(f"Colonnes : {', '.join(list(df.columns))}")
        
        results = search_in_dataframe(df, search_terms['DPD'], "DPD Detail")
        all_results.extend(results)
        
        # Chercher aussi dans supplements
        if 'dpd_supplements' in st.session_state and st.session_state.dpd_supplements is not None:
            df_supp = st.session_state.dpd_supplements
            st.info(f"DataFrame dpd_supplements trouvé : {len(df_supp)} lignes")
            st.caption(f"Colonnes : {', '.join(list(df_supp.columns))}")
            
            results = search_in_dataframe(df_supp, search_terms['DPD'], "DPD Suppléments")
            all_results.extend(results)
    else:
        st.error("❌ DPD : Aucune donnée dans session_state")
    
    # DHL
    st.markdown("---")
    st.markdown("## 🟠 DHL")
    if 'dhl_data' in st.session_state and st.session_state.dhl_data:
        df = get_df(st.session_state.dhl_data)
        if df is not None and len(df) > 0:
            st.info(f"DataFrame trouvé : {len(df)} lignes, {len(df.columns)} colonnes")
            st.caption(f"Colonnes : {', '.join(list(df.columns))}")
            
            results = search_in_dataframe(df, search_terms['DHL'], "DHL")
            all_results.extend(results)
        else:
            st.error("❌ Aucun DataFrame DHL")
    else:
        st.error("❌ DHL : Aucune donnée dans session_state")
    
    # RÉSUMÉ
    st.markdown("---")
    st.markdown("## 📋 RÉSUMÉ DES RÉSULTATS")
    
    if all_results:
        st.success(f"✅ {len(all_results)} résultat(s) trouvé(s)")
        
        st.markdown("### 🎯 Ce Que J'ai Trouvé :")
        
        for result in all_results:
            with st.expander(f"{result['module']} - {result['term']} trouvé dans colonne **{result['column']}**"):
                st.json(result['row'])
        
        st.markdown("---")
        st.error("""
        **📸 ACTION REQUISE :**
        
        Faites une **CAPTURE D'ÉCRAN COMPLÈTE** de cette page et envoyez-la moi.
        
        Je verrai :
        - Quelles colonnes contiennent vos numéros
        - Quelles colonnes contiennent les montants (3.72€, 2€, 19.94€, etc.)
        - La structure exacte de vos données
        
        Avec ça, je créerai un export qui utilise les BONNES colonnes !
        """)
    else:
        st.error("❌ AUCUN résultat trouvé")
        st.info("""
        **Vérifiez :**
        1. Avez-vous lancé les analyses dans les modules ?
        2. Les analyses sont-elles complètement terminées ?
        3. Les résultats s'affichent-ils dans les modules ?
        """)
