# ADR: Choix du détecteur de code-barres

## Contexte

Betterself offre la possibilité aux utilisateurs de scanner le code-barres d'un produit afin de récupérer plus facilement les renseignements nutritionnels de celui-ci. L'ajout de cette fonctionnalité nécessite d'avoir recours à une librairie qui permet de convertir une image sous un format pouvant être interprété par l'application. Dans notre cas, ces formats sont ceux utilisés sur les produits alimentaires, donc `EAN-13`, `EAN-8`, `UPC-A` et `UPC-E`.

Le résultat de cette opération vise à rechercher le produit au sein de la base de données _OpenFoodFacts_. Les enjeux considérés portent sur la rapidité et la facilité du détecteur à effectuer cette conversion alors que la luminosité de l'environnement ou la surface du produit analysé peut parfois affecter l'efficacité de la capture. De plus, une contrainte importante est celui de la plateforme choisi, soit une application Web **React**. Il doit donc fonctionner sur les navigateurs les plus communs (_Chrome, Safari et Firefox_).

## Options considérées

- API native du navigateur uniquement.
- Bibliothèques _JavaScript_ pures (QuaggaJS, html5-qrcode).
- SDK commercial (Scandit, Dynamsoft)

## Décision

**ZXing**, compilé en WebAssembly (`zxing-wasm`), servira de lecteur sur tous les appareils, même ceux qui ont une API native.

## Avantages

- **Comportement unique sur toutes les plateformes**. La configuration initiale utilisait _ZXing_ comme solution de dépannage, ce qui donnait des résultats irréguliers selon les paramètres d'utilisation.

- **Grande fiabilité**. Les premières expérimentations ont permis de voir que le lecteur natif échouait à lire un code-barres qui était facilement lu par _ZXing_.

- **Usage versatile**. Contrairement à d'autres solutions comme le lecteur natif d'un appareil, _ZXing_ n'a aucune dépendance à une technologie précise.

- **Respect de la vie privée**. L'analyse se fait entièrement par l'appareil, ce qui assure la confidentialité des images captées par la caméra.

- **Crédibilité**. Il s'agit d'une bibliothèque _Open source_ reconnue et maintenue depuis longtemps.

## Inconvénients

- **Poids du téléchargement**. L'utilisation local du lecteur utilise le fichier `.wasm`, qui est volumineux. Ce fichier doit être chargé uniquement lorsqu'on en a besoin lors de l'ouverture du lecteur.
- **Moins performante**. `WebAssembly` est moins rapide que la solution native. Cet enjeu est atténué une analyse qui s'effectue par intervalle de _200 ms_.
- **Deux dépendances à des librairies externes** au sein du projet (`barcode-detector` et `zxing-wasm`). Les mises à jour de sécurité devront être faits le moment venu.
- **Lectures erronées possibles.** La lecture du code-barres peut être erronée. Par contre, même si la lecture est exacte, l'association à une entrée _OpenFoodFacts_ peut également retourné le mauvais résultat.

## Aternatives rejetées

- **API native seule** : absente de Safari/iOS et de Firefox, et elle a échoué au test réel.
- **Natif + ZXing en solution de rechange** : deux comportements différents selon l'appareil ont été observés lors des tests. Une complexité ajoutée au code sans gain démontré en pratique.
- **QuaggaJS / html5-qrcode** : projets moins activement maintenus et généralement moins robustes que _ZXing_ compilé en WebAssembly.
- **SDK commercial** : très performant, mais payant, propriétaire, et souvent lié à l'envoi de télémétrie. Usage disproportionné pour le projet selon _Claude_.

## Conclusion

**ZXing** offre un lecteur fiable, uniforme et autonome, dont le comportement peut être vérifié facilement dans un environnement de test. Son coût en taille et en performance est contenu par le chargement différé (lors de son utilisation uniquement) et par l'intervalle d'analyse de _200 ms_. La saisie manuelle du code reste disponible en dernier recours si une erreur de lecture se produit.
