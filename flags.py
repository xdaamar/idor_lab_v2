"""Sumber tunggal flag untuk target lab dan platform penilaian."""

FLAGS = {
    "LAB1": "FLAG{invoice_1004_bocor}",
    "LAB2": "FLAG{profil_query_id_tanpa_cek}",
    "LAB3": "FLAG{header_user_id_dipercaya}",
    "LAB4": "FLAG{items_nested_tanpa_owner}",
}

# Urutan pengerjaan yang disarankan + bobot dasar (lihat tabel labs)
LAB_ORDER = ["LAB1", "LAB2", "LAB3", "LAB4"]