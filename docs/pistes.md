# Pistes pour plus tard

## Lambert physique pilote La Baguette

Idée : demander à voix haute à Lambert physique (le robot Reachy Mini) de piloter La Baguette, par exemple « un tampon de 500 m autour des gares ».

Ce qui est établi :
- Lambert physique tourne aujourd'hui avec ElevenLabs, un service en ligne : la voix part sur leurs serveurs. Pour piloter La Baguette sans contredire « rien ne quitte votre poste », la chaîne doit être locale : reconnaissance vocale sur le poste (Whisper, par exemple), Lambert 93 pour comprendre la demande, une voix locale (macOS ou Piper) pour répondre.
- Côté plugin : La Baguette écouterait sur `localhost` uniquement et recevrait la demande en texte, comme si elle avait été tapée dans le panneau.
- La validation du plan reste humaine, par un clic dans QGIS.

À préciser avant de commencer :
- le modèle de Reachy Mini (Lite, relié au Mac en USB, ou sans fil) ;
- comment Lambert physique est programmé aujourd'hui (SDK Python, application Reachy, agent ElevenLabs) et où se trouve son code.
