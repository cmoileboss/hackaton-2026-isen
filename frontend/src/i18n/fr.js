export default {
  brand: "Assistant de stand",
  newChat: "Nouvelle conversation",
  history: "Historique",
  noHistory: "Aucune conversation pour l'instant.",
  exportPdf: "Export PDF",
  printTitle: "Assistant technique de stand — export de la conversation",
  nothingToExport: "Aucune conversation à exporter.",
  placeholder: "Posez votre question…",
  send: "Envoyer",
  langToggle: "EN",
  tooLong: "Question trop longue ({max} caractères maximum).",

  // Disponibilité du backend
  online: "Serveur connecté",
  offline: "Serveur injoignable",
  checking: "Connexion…",
  bannerOffline: "Serveur injoignable : vérifiez que l'API est démarrée et la connexion réseau du stand.",

  // Accueil
  welcomeTitle: "Une question", welcomeTitle2: "technique ?",
  welcomeText: "Réponses tirées de la documentation de l'écurie, avec leurs sources.",
  sugg1: "Comment diagnostiquer une surchauffe moteur ?",
  sugg2: "Quelle est la procédure de vidange d'huile de la Mistral M26 ?",
  sugg3: "Quelles sont les spécifications du moteur V8T ?",

  // Indice de confiance
  conf_high: "Confiance élevée", conf_medium: "Confiance moyenne", conf_low: "Confiance faible",
  conf_unknown: "Information absente",
  confTitle: "Confiance estimée d'après la réponse (formulation, sources citées).",
  lowConfTitle: "Réponse peu certaine",
  lowConfText: "Vérifiez le document source avant d'intervenir.",
  confHedging: "La réponse contient des formulations hésitantes.",
  confNoCitation: "La réponse ne cite pas ses sources.",
  confCitationMismatch: "Les documents cités ne correspondent pas aux sources trouvées.",
  confNoSources: "Aucun passage de la documentation n'a été trouvé.",
  confEmpty: "La réponse est vide.",
  unknownTitle: "Je ne sais pas",
  unknownText: "La documentation ne contient pas cette information. Reformulez la question ou consultez l'ingénieur responsable.",
  closestSources: "Passages les plus proches (non utilisés pour répondre)",

  // Réponses
  sources: "Sources",
  noSources: "Aucun passage de la documentation n'a été trouvé pour cette question.",
  documentN: "Document n°{id}",
  passageN: "passage {n}",
  revision: "rév.",
  copy: "Copier", copied: "Copié ✓",
  thinking: "Recherche dans la documentation…",
  retry: "Réessayer",

  // Erreurs
  err_title: "La question n'a pas abouti",
  err_NETWORK: "Le serveur ne répond pas. Vérifiez que l'API est démarrée, puis réessayez.",
  err_TIMEOUT: "Le délai de réponse est dépassé : le LLM met trop de temps à répondre. Réessayez.",
  err_QUOTA: "Quota d'appels au LLM dépassé. Patientez quelques instants, puis réessayez.",
  err_INVALID: "La question n'a pas été acceptée par le serveur.",
  emptyTitle: "Aucun document trouvé",
  err_EMPTY: "La documentation ne contient aucun passage en rapport avec cette question.",
  err_NOT_FOUND: "La route de l'API est introuvable : vérifiez l'adresse configurée (VITE_API_URL).",
  err_SERVER: "Le serveur a rencontré une erreur (recherche documentaire ou LLM indisponible). Réessayez.",
};
