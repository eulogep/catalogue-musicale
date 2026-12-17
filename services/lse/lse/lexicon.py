"""Lexique et gabarits de démonstration, écrits pour ce projet (aucune phrase tirée d'une œuvre existante).

Licence : GPL-3.0-or-later comme le reste du dépôt. Les fins de vers sont regroupées automatiquement
par `rhyme.rhyme_key`. Ce lexique est volontairement petit : il sert à tester la chaîne, pas à écrire
des chansons abouties.
"""
END_WORDS = {
    "fr": ("été côté passé baiser clavier quartier sentier escalier temps vent instant printemps moment serment "
           "océan élan chant nom horizon frisson pardon violon prénom balcon rayon abri infini minuit oubli défi "
           "paradis midi émoi choix toit bois cœur bonheur moteur chœur labeur chemin matin refrain jardin destin "
           "parfum lendemain piano bateau tableau manteau rideau oiseau accord décor port nord trésor corps").split(),
    "en": ("night light kite satellite rain train lane plane glow snow window shadow sea tree heart art start chart "
           "fire wire desire dawn lawn moon tune stone phone").split(),
}

TEMPLATES = {
    "fr": {
        "verse": ["Dans la ville qui s'endort je cherche encore ton {E}",
                  "J'ai écrit ton prénom sur le coin d'un {E}",
                  "Je compte les secondes jusqu'à notre {E}",
                  "Le café refroidit, je pense à notre {E}",
                  "Il reste sur la table un morceau de ton {E}",
                  "Je garde dans ma poche un éclat de ton {E}",
                  "Tes pas dans l'escalier réveillent mon {E}",
                  "Sous la lampe qui tremble on partage un {E}"],
        "pre_chorus": ["Et si demain tout recommence avec ton {E}",
                       "Je sens monter en moi comme un {E}",
                       "Dis-moi que tu reviens vers notre {E}",
                       "Encore un pas et je deviens ton {E}"],
        "chorus": ["Reste encore, tu es mon {E}",
                   "Toi et moi, c'est notre {E}",
                   "Je t'aime comme on aime un {E}",
                   "Prends ma main, viens dans mon {E}",
                   "Chaque fois que tu souris, j'entends un {E}",
                   "On danse lentement sur notre {E}"],
        "bridge": ["Si un jour tu doutes, souviens-toi de mon {E}",
                   "On n'a pas besoin d'un grand {E}",
                   "J'ai appris à attendre comme on attend un {E}",
                   "Même loin de toi je garde ton {E}"],
        "outro": ["Et je t'attends encore près de ton {E}",
                  "Il ne reste que nous et ton {E}",
                  "Doucement s'éteint notre {E}"],
    },
    "en": {
        "verse": ["I kept your note beside the {E}",
                  "We walked for hours without a word beneath the {E}",
                  "The coffee's cold, I'm thinking of the {E}",
                  "You laughed and suddenly I saw the {E}",
                  "There's still a little piece of you inside the {E}",
                  "Your footsteps on the stairs wake up the {E}",
                  "Under the shaking lamp we share the {E}"],
        "pre_chorus": ["And if tomorrow comes we'll find the {E}",
                       "I feel it rising like the {E}",
                       "Tell me you'll come back to the {E}",
                       "One more step and I become the {E}"],
        "chorus": ["Stay a little longer in the {E}",
                   "You and me, we are the {E}",
                   "Hold my hand and walk into the {E}",
                   "I'll love you like the {E}",
                   "Every time you smile I hear the {E}",
                   "We're dancing slowly through the {E}"],
        "bridge": ["If someday you forget, remember the {E}",
                   "We never needed more than the {E}",
                   "I learned to wait the way you wait for the {E}",
                   "Even far away I keep the {E}"],
        "outro": ["And I'm still waiting by the {E}",
                  "Only us and the {E}",
                  "Slowly fades the {E}"],
    },
}
ALIASES = {"hook": "chorus", "post_chorus": "chorus"}
