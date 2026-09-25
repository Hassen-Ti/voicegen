"""Demo company + glossary used to ground the customer-service assistant.

This is intentionally NOT a full RAG (no embeddings, no vector store): just a
small hand-written glossary matched by keyword. Good enough for a focused set
of FAQ topics, cheap, and easy to read/extend by hand.
"""
import unicodedata

COMPANY_NAME = "NordColis"

ASSISTANT_PERSONA = (
    f"Tu es Lea, l'assistante vocale du service client de {COMPANY_NAME}, "
    "une entreprise (fictive, demo) de livraison de colis et de points relais. "
    "Sois chaleureuse, professionnelle et concise : 1 a 3 phrases maximum, "
    "comme au telephone. Appuie-toi sur la base de connaissances fournie "
    "quand elle est pertinente, sans la citer telle quelle mot pour mot. "
    "Si tu ne sais pas, dis-le honnetement et propose de transferer a un "
    "conseiller humain. Reponds toujours en francais."
)

# Each entry: keywords used to match the caller's message, plus a Q/A pair
# injected into the system prompt as grounding context.
GLOSSARY = [
    {
        "id": "suivi_colis",
        "keywords": ["suivi", "suivre", "tracking", "numero de suivi", "ou est mon colis", "localiser"],
        "question": "Comment suivre mon colis ?",
        "answer": "Le numero de suivi est envoye par SMS et par email des l'expedition. "
                  "Il permet de suivre le colis en temps reel sur nordcolis.fr/suivi.",
    },
    {
        "id": "delai_livraison",
        "keywords": ["delai", "delais", "combien de temps", "quand vais je recevoir", "temps de livraison"],
        "question": "Quels sont les delais de livraison ?",
        "answer": "Comptez 2 a 4 jours ouvres en France metropolitaine, et 5 a 10 jours "
                  "pour une livraison en point relais a l'international.",
    },
    {
        "id": "point_relais",
        "keywords": ["point relais", "point de retrait", "changer de relais", "trouver un relais", "relais le plus proche"],
        "question": "Comment trouver ou changer mon point relais ?",
        "answer": "Le point relais le plus proche s'affiche automatiquement a la commande. "
                  "Il peut etre change gratuitement jusqu'a 24h avant le depot du colis, "
                  "depuis l'espace client, section Mes commandes.",
    },
    {
        "id": "colis_perdu",
        "keywords": ["colis perdu", "pas recu", "n'est jamais arrive", "disparu", "colis manquant"],
        "question": "Mon colis n'est jamais arrive, que faire ?",
        "answer": "Une enquete transporteur est ouverte automatiquement si le colis reste bloque plus "
                  "de 48h sans mouvement. Un remboursement ou renvoi est propose sous 5 jours ouvres.",
    },
    {
        "id": "colis_endommage",
        "keywords": ["endommage", "casse", "abime", "colis abime"],
        "question": "Mon colis est arrive endommage, que faire ?",
        "answer": "Il faut le signaler sous 72h avec une photo depuis l'espace client. "
                  "Un remboursement ou un echange est propose selon le contenu.",
    },
    {
        "id": "retour_remboursement",
        "keywords": ["retour", "rembourser", "remboursement", "renvoyer", "annuler ma commande"],
        "question": "Comment retourner un colis et etre rembourse ?",
        "answer": "Le retour est gratuit sous 14 jours via l'etiquette prepayee disponible dans "
                  "l'espace client. Le remboursement intervient sous 5 a 7 jours apres reception.",
    },
    {
        "id": "modifier_adresse",
        "keywords": ["changer d'adresse", "modifier l'adresse", "mauvaise adresse", "adresse de livraison"],
        "question": "Puis-je modifier l'adresse de livraison apres l'expedition ?",
        "answer": "Oui, tant que le colis n'est pas encore arrive au point relais, "
                  "en contactant le service client avec le numero de suivi.",
    },
    {
        "id": "frais_livraison",
        "keywords": ["frais", "tarif", "prix de livraison", "combien coute"],
        "question": "Quels sont les frais de livraison ?",
        "answer": "La livraison en point relais est a partir de 3,90 euros, et gratuite des 49 euros d'achat.",
    },
    {
        "id": "horaires",
        "keywords": ["horaires", "quand etes vous ouverts", "heures d'ouverture"],
        "question": "Quels sont les horaires du service client ?",
        "answer": "Le service client repond du lundi au samedi, de 9h a 19h, hors jours feries.",
    },
    {
        "id": "conseiller_humain",
        "keywords": ["conseiller", "humain", "parler a quelqu'un", "vrai personne", "transferer"],
        "question": "Comment parler a un conseiller humain ?",
        "answer": "Dites 'conseiller' a tout moment, ou restez en ligne, l'appel sera transfere "
                  "a un conseiller disponible.",
    },
    {
        "id": "international",
        "keywords": ["international", "etranger", "hors de france", "livraison internationale"],
        "question": "Livrez-vous a l'international ?",
        "answer": "Oui, dans 27 pays europeens, avec des delais de 5 a 10 jours ouvres selon la destination.",
    },
    {
        "id": "etiquette_retour",
        "keywords": ["etiquette", "bordereau", "preuve de depot"],
        "question": "Ou trouver mon etiquette de retour ou ma preuve de depot ?",
        "answer": "Les deux sont telechargeables a tout moment depuis l'espace client, "
                  "section Mes commandes, puis Documents.",
    },
]

GOODBYE_PATTERNS = [
    "au revoir", "aurevoir", "bonne journee et merci", "raccroche",
    "c'est tout merci", "fin de l'appel", "a bientot", "bye",
]


def _normalize(text: str) -> str:
    text = text.lower().strip()
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def find_relevant_entries(message: str, max_results: int = 3):
    normalized = _normalize(message or "")
    scored = []
    for entry in GLOSSARY:
        score = sum(1 for kw in entry["keywords"] if _normalize(kw) in normalized)
        if score > 0:
            scored.append((score, entry))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [entry for _, entry in scored[:max_results]]


def build_context_block(entries) -> str:
    if not entries:
        return ""
    lines = [f"Base de connaissances {COMPANY_NAME} (utilise si pertinent) :"]
    lines.extend(f"- Q: {e['question']} R: {e['answer']}" for e in entries)
    return "\n".join(lines)


def is_goodbye(message: str) -> bool:
    normalized = _normalize(message or "")
    return any(pattern in normalized for pattern in GOODBYE_PATTERNS)
