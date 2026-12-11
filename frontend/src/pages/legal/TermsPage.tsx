import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import { formatLongDate } from "../../lib/date";
import { TERMS_EFFECTIVE_DATE, TERMS_VERSION } from "../../lib/terms";

/*
 * Conditions d'utilisation et politique de confidentialité (page publique).
 *
 * IMPORTANT : ce texte est une première version rédigée à partir du code de
 * l'application. Ce n'est pas un avis juridique. Il doit être relu (idéalement
 * par une personne compétente en droit québécois de la vie privée) et chaque
 * nouveau marqueur « [À COMPLÉTER : …] » doit être rempli avant la mise en production.
 *
 * Le texte décrit seulement ce que l'application fait vraiment. Si une donnée,
 * un fournisseur ou un traitement change dans le code, mettre ce texte à jour,
 * puis changer TERMS_VERSION et TERMS_EFFECTIVE_DATE (lib/terms.ts) et la
 * version du backend (core/terms.py) : les nouvelles inscriptions accepteront
 * alors la nouvelle version.
 */

const SECTIONS = [
    { id: "conditions", title: "Conditions d'utilisation" },
    { id: "confidentialite", title: "Politique de confidentialité" },
];

// Liste à puces, dans le style des paragraphes : même taille fixe (16px) et même
// interligne que p dans index.css. text-base suivrait la racine (18px sur ordinateur).
function List({ children }: { children: React.ReactNode }) {
    return <ul className="list-disc space-y-1 pl-5 text-[16px] leading-[135%] text-muted">{children}</ul>;
}

// Sous-titre d'une partie : les styles de base ne définissent que h1 et h2.
function Subheading({ children }: { children: React.ReactNode }) {
    return <h3 className="mt-4 font-semibold text-foreground">{children}</h3>;
}

export function TermsPage() {
    return (
        <main className="flex min-h-screen w-full justify-center bg-background p-4">
            <Card className="w-full max-w-2xl bg-surface text-left">
                <h1 className="mt-0">Conditions et confidentialité</h1>
                <p>
                    Version {TERMS_VERSION}, en vigueur le {formatLongDate(TERMS_EFFECTIVE_DATE)}.
                </p>

                <nav aria-label="Sections" className="mt-4">
                    <List>
                        {SECTIONS.map((section) => (
                            <li key={section.id}>
                                <a href={`#${section.id}`} className="font-bold text-primary-ink">
                                    {section.title}
                                </a>
                            </li>
                        ))}
                    </List>
                </nav>

                <section id="conditions" className="mt-8 flex scroll-mt-4 flex-col gap-3">
                    <h2>Conditions d'utilisation</h2>

                    <Subheading>Le service</Subheading>
                    <p>
                        BetterSelf vous aide à suivre votre alimentation et votre poids : journal
                        alimentaire, recettes, pesées, objectif de poids et cibles de calories et de
                        macronutriments (protéines, glucides, lipides).
                    </p>

                    <Subheading>Un outil, pas un avis médical</Subheading>
                    <p>
                        BetterSelf ne remplace pas l'avis d'un médecin, d'une diététiste-nutritionniste
                        ou d'un autre professionnel de la santé. Les cibles de calories et de
                        macronutriments sont des <strong>estimations</strong> calculées par une formule
                        générale à partir de votre âge, de votre sexe, de votre taille, de votre poids
                        et de votre niveau d'activité. Elles ne tiennent pas compte de votre état de
                        santé. Les valeurs nutritives des aliments peuvent aussi contenir des erreurs.
                        Consultez un professionnel avant de changer votre alimentation, surtout si vous
                        êtes enceinte, si vous avez une maladie, un trouble alimentaire ou des besoins
                        particuliers.
                    </p>

                    <Subheading>Âge minimal</Subheading>
                    <p>
                        Vous devez avoir au moins 14 ans pour créer un compte. Au Québec, une personne
                        de moins de 14 ans ne peut pas consentir seule à la collecte de ses
                        renseignements personnels.
                    </p>

                    <Subheading>Votre compte</Subheading>
                    <List>
                        <li>Utilisez une adresse courriel qui vous appartient et que vous consultez.</li>
                        <li>Gardez votre mot de passe secret. Vous êtes responsable de ce qui est fait avec votre compte.</li>
                        <li>Entrez des renseignements exacts : les cibles en dépendent.</li>
                        <li>
                            N'utilisez pas le service pour nuire à d'autres personnes ou au service
                            lui-même (par exemple en tentant d'accéder au compte de quelqu'un d'autre).
                        </li>
                    </List>

                    <Subheading>Aliments que vous créez</Subheading>
                    <p>
                        Les aliments que vous ajoutez (nom, marque, description, valeurs nutritives)
                        rejoignent la liste d'aliments commune : les autres utilisateurs peuvent les
                        trouver et les utiliser. Votre nom ou votre courriel n'y est jamais affiché.
                        N'y mettez pas de renseignements personnels. Vos recettes, votre journal et vos
                        pesées, eux, restent privés.
                    </p>

                    <Subheading>Données alimentaires</Subheading>
                    <p>
                        Une partie des aliments provient d'Open Food Facts, une base de données
                        ouverte et collaborative offerte sous la licence Open Database License (ODbL).
                        Ces données sont fournies telles quelles, sans garantie d'exactitude.
                    </p>

                    <Subheading>Disponibilité et responsabilité</Subheading>
                    <p>
                        L'application est offerte « tel quel » et selon les disponibilités techniques. 
                        Nous nous efforçons d'assurer le bon fonctionnement de l'application, sans 
                        toutefois garantir un accès continu, ininterrompu ou exempt d'erreurs. 
                        Certaines fonctionnalités peuvent être temporairement indisponibles en raison 
                        de travaux de maintenance, de mises à jour, de défaillances techniques ou de 
                        circonstances indépendantes de notre volonté.
                        
                        Nous nous réservons le droit de modifier, de suspendre ou de mettre fin à certaines 
                        fonctionnalités ou au service, sous réserve des obligations légales applicables.
                    </p>
                    <p>
                        L'utilisateur demeure responsable de l'utilisation qu'il fait des informations et des 
                        fonctionnalités proposées par BetterSelf, notamment dans le cadre de ses décisions 
                        alimentaires et de ses objectifs de poids.
                    </p>
                    <p>
                        
                        Dans les limites permises par les lois applicables, BetterSelf ne garantit pas 
                        l'exactitude, l'exhaustivité ou la pertinence des informations nutritionnelles, 
                        des calculs ou des recommandations générées par l'application.
                        
                        BetterSelf ne peut être tenue responsable des dommages résultant d'une utilisation 
                        inappropriée de l'application ou de décisions prises par l'utilisateur sur la seule 
                        base des informations qui y sont présentées, sous réserve des responsabilités qui 
                        ne peuvent être exclues ou limitées par la loi.
                        
                        Aucune disposition des présentes conditions d'utilisation n'a pour effet de limiter 
                        les droits ou les recours dont bénéficie l'utilisateur en vertu des lois applicables.
                    </p>

                    <Subheading>Fin de l'utilisation</Subheading>
                    <p>
                        Vous pouvez cesser d'utiliser BetterSelf et supprimer votre compte en tout
                        temps (voir « Vos droits » ci-dessous). Nous nous réservons le 
                        droit de suspendre temporairement ou de fermer un compte BetterSelf dans les 
                        situations suivantes :
                    </p>

                    <List>
                        <li>L'utilisateur ne respecte pas les présentes conditions d'utilisation.</li>
                        <li>L'utilisateur utilise l'application à des fins frauduleuses, illégales ou abusives.</li>
                        <li>L'utilisateur tente de compromettre la sécurité, l'intégrité ou le fonctionnement de l'application ou de ses systèmes.</li>
                        <li>L'utilisateur transmet volontairement des renseignements faux ou trompeurs dans le but de contourner les mécanismes de 
                            sécurité ou les règles de fonctionnement de l'application.</li>
                        <li>L'utilisation du compte entraîne un risque pour les autres utilisateurs, pour l'exploitant ou pour les infrastructures de BetterSelf.</li>
                        <li>Une obligation légale ou une demande d'une autorité compétente exige la suspension ou la fermeture du compte.</li>
                    </List>

                    <p>
                        Lorsque les circonstances le permettent, l'utilisateur sera informé de la suspension ou 
                        de la fermeture de son compte ainsi que du motif applicable. Il pourra également être invité 
                        à corriger la situation à l'origine de la suspension, lorsque cela est possible. 
                        En cas de risque immédiat pour la sécurité, de fraude présumée ou de situation nécessitant 
                        une intervention urgente, la suspension ou la fermeture du compte pourra être effectuée sans préavis.
                    </p>

                    <p>
                        La fermeture d'un compte entraîne la perte de l'accès aux fonctionnalités et aux données associées 
                        au compte, sous réserve des obligations légales applicables en matière de conservation et de protection 
                        des renseignements personnels.
                    </p>



                    <Subheading>Modifications</Subheading>
                    <p>
                        Ces conditions portent un numéro de version. Si elles changent, la nouvelle
                        version et sa date d'entrée en vigueur sont publiées sur cette page.
                    </p>

                    <p>
                        Nous nous réservons le droit de modifier les présentes conditions d'utilisation afin 
                        de tenir compte de l'évolution de BetterSelf, de ses fonctionnalités ou des exigences légales applicables.
                        Lorsqu'une modification est apportée, la nouvelle version des conditions d'utilisation est publiée 
                        dans l'application ou sur le site Web de BetterSelf, accompagnée de sa date de mise à jour.
                    </p>

                    <p>
                        Les utilisateurs disposant d'un compte actif seront informés des modifications par courrier électronique, 
                        à l'adresse associée à leur compte. Ce courriel présentera sommairement les changements apportés et, 
                        lorsque nécessaire, invitera les utilisateurs à consulter et à accepter la nouvelle version des 
                        conditions d'utilisation.                    
                    </p>

                    <p>
                        Lorsque l'acceptation d'une nouvelle version est requise, les utilisateurs pourront être invités 
                        à confirmer leur accord lors de leur prochaine connexion à l'application. 
                        Le refus des nouvelles conditions peut entraîner la restriction de l'accès au service ou la fermeture 
                        du compte, sous réserve des droits et recours prévus par les lois applicables.

                        La date de la dernière mise à jour est indiquée dans les présentes conditions d'utilisation.
                    </p>
                </section>

                <section id="confidentialite" className="mt-8 flex scroll-mt-4 flex-col gap-3">
                    <h2>Politique de confidentialité</h2>
                    <p>
                        Cette politique explique quels renseignements personnels BetterSelf recueille,
                        pourquoi, avec qui ils sont partagés, et comment exercer vos droits. Elle
                        s'appuie sur la Loi sur la protection des renseignements personnels dans le
                        secteur privé du Québec, modifiée par la Loi 25.
                    </p>

                    <Subheading>Responsable de la protection des renseignements personnels</Subheading>
                    <p>
                        Une personne est responsable de la protection de vos renseignements et répond
                        à vos questions et à vos demandes :
                        <br /><br />
                        <strong>Nom :</strong> Alexandre Cloutier<br />
                        <strong>Courriel :</strong> info@cloutierdev.com<br />
                        <strong>Téléphone :</strong> 418-930-2227
                    </p>

                    <Subheading>Renseignements que nous recueillons</Subheading>
                    <p>Ceux que vous fournissez :</p>
                    <List>
                        <li>
                            <strong>Compte :</strong> votre adresse courriel et votre mot de passe. Le
                            mot de passe n'est jamais conservé tel quel : seule une empreinte
                            (hachage Argon2) est enregistrée.
                        </li>
                        <li>
                            <strong>Profil :</strong> votre prénom (facultatif), votre année de
                            naissance, votre sexe, votre taille et votre niveau d'activité physique.
                        </li>
                        <li>
                            <strong>Objectif :</strong> le type d'objectif (perdre du poids, maintenir,
                            prendre du muscle, recomposition), le rythme choisi, le poids de départ, et
                            si vous les indiquez, un poids cible et une date cible.
                        </li>
                        <li>
                            <strong>Pesées :</strong> la date et le poids de chaque pesée.
                        </li>
                        <li>
                            <strong>Journal alimentaire :</strong> les aliments et les recettes que
                            vous consommez, la quantité, le repas (déjeuner, dîner, souper, collation),
                            la date et l'heure, et les notes que vous ajoutez.
                        </li>
                        <li>
                            <strong>Recettes :</strong> le nom, la description, les ingrédients, le
                            poids total et le nombre de portions.
                        </li>
                        <li>
                            <strong>Aliments créés :</strong> le nom, la marque, la description, la
                            catégorie, les valeurs nutritives et le code-barres que vous entrez.
                        </li>
                    </List>
                    <p>Ceux que l'application produit :</p>
                    <List>
                        <li>
                            <strong>Cibles nutritionnelles :</strong> calories de maintien, calories
                            cibles et macronutriments, calculés à partir de votre profil et de votre
                            poids, avec leur historique.
                        </li>
                        <li>
                            <strong>Jetons de sécurité :</strong> les liens de confirmation du
                            courriel et de réinitialisation du mot de passe, ainsi que les jetons de
                            session qui vous gardent connecté sur chaque appareil. Seule une
                            empreinte (SHA-256) de ces jetons est conservée, avec leurs dates de
                            création, d'expiration et d'utilisation.
                        </li>
                        <li>
                            <strong>Dates techniques :</strong> création du compte, confirmation du
                            courriel, dernier changement de mot de passe, dernier avis « vous avez déjà
                            un compte », création et modification des entrées.
                        </li>
                        <li>
                            <strong>Consentement :</strong> la date à laquelle vous avez accepté ces
                            conditions et le numéro de la version acceptée.
                        </li>
                    </List>
                    <p>
                        Votre poids, votre alimentation et vos objectifs peuvent révéler des
                        renseignements sur votre santé. Nous les traitons comme des renseignements
                        sensibles : ils ne servent qu'aux fins décrites ici.
                    </p>

                    <Subheading>Caméra</Subheading>
                    <p>
                        Si vous utilisez le lecteur de code-barres, votre navigateur vous demande
                        l'accès à la caméra. L'image est analysée directement sur votre appareil :
                        elle n'est ni envoyée ni enregistrée. Seul le numéro du code-barres lu est
                        envoyé au serveur pour trouver l'aliment.
                    </p>

                    <Subheading>Pourquoi nous les utilisons</Subheading>
                    <List>
                        <li>Créer votre compte, vous connecter et protéger l'accès à vos données.</li>
                        <li>
                            Calculer vos cibles de calories et de macronutriments, et les mettre à
                            jour quand votre poids ou votre profil change.
                        </li>
                        <li>Afficher votre journal, vos recettes, vos pesées et votre progression.</li>
                        <li>
                            Vous envoyer les courriels nécessaires au compte : confirmation de
                            l'adresse, réinitialisation du mot de passe, et avis si quelqu'un tente de
                            s'inscrire avec votre adresse.
                        </li>
                    </List>
                    <p>
                        Nous ne vendons pas vos renseignements. Nous ne les utilisons pas pour de la
                        publicité, et nous n'envoyons pas d'infolettre.
                    </p>

                    <Subheading>Votre consentement</Subheading>
                    <p>
                        En cochant la case à l'inscription, vous consentez à la collecte et à
                        l'utilisation de vos renseignements pour les fins ci-dessus. Le profil, les
                        pesées et le journal ne sont recueillis que si vous les entrez. Vous pouvez
                        retirer votre consentement en tout temps en supprimant votre compte; le
                        service ne peut pas fonctionner sans ces renseignements.
                    </p>

                    <Subheading>Fournisseurs et autres tiers</Subheading>
                    <List>
                        <li>
                            <strong>Hébergement :</strong> l'application et sa base de données sont
                            hébergées par Amazon Web Services (AWS Lightsail), dans la région Canada
                            (Centre), à Montréal.
                        </li>
                        <li>
                            <strong>Courriels :</strong> les courriels du compte sont transmis par un
                            fournisseur d'envoi de courriels, Amazon Simple Email Service (Amazon SES),
                            dans la même région, à Montréal. Il reçoit votre adresse et le contenu
                            du message.
                        </li>
                        <li>
                            <strong>Open Food Facts :</strong> une copie de la base publique est
                            importée sur notre serveur. Vos recherches et vos codes-barres ne sont pas
                            transmis à Open Food Facts. Les liens vers son site ne s'ouvrent que si
                            vous cliquez dessus.
                        </li>
                    </List>
                    <p>
                        Aucun outil de statistiques, de publicité ou de réseau social n'est intégré à
                        l'application. Les polices de caractères sont fournies par l'application
                        elle-même.
                    </p>

                    <Subheading>Témoins et stockage dans le navigateur</Subheading>
                    <p>
                        BetterSelf utilise un seul témoin (cookie), strictement nécessaire à la
                        connexion. Il contient un jeton de session qui vous garde connecté. Ce témoin
                        est inaccessible aux scripts de la page, n'est transmis qu'en connexion
                        sécurisée (HTTPS) et n'est envoyé qu'à BetterSelf. Chaque utilisation le
                        renouvelle : il expire après 60 jours sans utilisation, et il est effacé à la
                        déconnexion. Aucun témoin de statistiques ou de publicité n'est utilisé.
                    </p>
                    <p>
                        Un jeton d'accès de courte durée (15 minutes) est aussi gardé dans le
                        stockage local de votre navigateur. Il est remplacé automatiquement tant que
                        votre session est ouverte et effacé à la déconnexion. L'application peut aussi garder ses propres fichiers (pages,
                        images) en cache pour se charger plus vite, sans vos données.
                    </p>

                    <Subheading>Où et combien de temps</Subheading>
                    <p>
                        Vos renseignements sont hébergés au Québec, dans les centres de données
                        d'Amazon Web Services à Montréal (région Canada, Centre). C'est aussi le cas
                        de la base de données, des copies de sauvegarde et de l'envoi des courriels.
                        Ils ne sont pas communiqués à l'extérieur du Québec. Si cela devait changer,
                        une évaluation des facteurs relatifs à la vie privée serait réalisée au
                        préalable, comme l'exige la Loi 25, et cette politique serait mise à jour.
                    </p>
                    <p>
                        Vos renseignements personnels sont conservés tant que votre compte existe et 
                        qu'ils sont nécessaires à la fourniture du service. Les comptes qui n'ont jamais 
                        été confirmés sont automatiquement supprimés après un délai de 30 jours suivant leur 
                        création. Les comptes inactifs ne sont pas automatiquement supprimés. Ils sont conservés 
                        jusqu'à ce que l'utilisateur demande leur suppression ou qu'une autre situation 
                        justifie leur fermeture conformément aux présentes conditions.
                    </p>

                    <p> 
                        Lorsqu'un compte est supprimé, le profil, les objectifs, les cibles nutritionnelles, 
                        les pesées, le journal alimentaire, les recettes personnelles et les jetons associés 
                        au compte sont supprimés immédiatement des systèmes actifs. Les aliments que vous
                        avez créés restent dans la liste commune, puisque d'autres utilisateurs peuvent
                        les avoir ajoutés à leur journal, mais tout lien avec vous est retiré. Les jetons d'authentification expirés 
                        sont supprimés automatiquement dans un délai maximal de 30 jours suivant leur expiration.
                    </p>
                    <p>
                        Les journaux techniques du serveur peuvent être conservés pendant une période maximale 
                        de 12 mois à des fins de sécurité, de diagnostic et de prévention des abus. 
                        Les copies de sauvegarde peuvent subsister pendant une période maximale de 90 jours après 
                        leur création. Les renseignements associés à un compte supprimé disparaissent progressivement 
                        de ces copies au fur et à mesure de leur renouvellement. 
                        Ces copies ne sont pas utilisées pour rétablir un compte supprimé, sauf en cas de nécessité 
                        technique exceptionnelle.
                    </p>

                    <p>
                        Les renseignements qui doivent être conservés en vertu d'une obligation légale 
                        peuvent être conservés pendant la période requise par cette obligation. 
                        Ils demeurent protégés et ne sont utilisés qu'aux fins justifiant leur conservation.
                    </p>

                    <Subheading>Sécurité</Subheading>
                    <List>
                        <li>Les mots de passe sont hachés avec Argon2 : personne ne peut les lire, pas même nous.</li>
                        <li>
                            Les liens envoyés par courriel servent une seule fois et expirent : 24
                            heures pour la confirmation du courriel, une heure pour la
                            réinitialisation du mot de passe. Seule leur empreinte est conservée.
                        </li>
                        <li>Changer de mot de passe ferme toutes les sessions ouvertes.</li>
                        <li>Chaque personne n'a accès qu'à ses propres données.</li>
                    </List>
                    <p>
                        En cas d'incident de confidentialité présentant un risque de préjudice
                        sérieux, nous avisons les personnes concernées et la Commission d'accès à
                        l'information du Québec, comme l'exige la loi.
                    </p>

                    <Subheading>Vos droits</Subheading>
                    <List>
                        <li>
                            <strong>Accès et rectification :</strong> vous pouvez consulter et
                            corriger votre profil, votre objectif, vos pesées, votre journal et vos
                            recettes directement dans l'application. Les aliments que vous avez créés
                            ne peuvent pas encore être modifiés dans l'application, puisqu'ils
                            peuvent figurer dans le journal d'autres utilisateurs; pour en faire
                            corriger un, écrivez au responsable. Vous pouvez aussi demander une copie
                            de vos renseignements au responsable.
                        </li>
                        <li>
                            <strong>Retrait du consentement et suppression :</strong> vous pouvez
                            supprimer votre compte en tout temps à partir de votre profil, dans la
                            section « Mes données », en confirmant avec votre mot de passe. La
                            suppression est immédiate et définitive : vos sessions sont fermées et
                            vos renseignements sont effacés comme décrit dans « Où et combien de
                            temps ». Avant de supprimer votre compte, vous pouvez télécharger une
                            copie de vos données.
                        </li>
                        <li>
                            <strong>Portabilité :</strong> vous pouvez demander une copie de vos 
                            renseignements personnels informatisés que vous avez fournis à BetterSelf, 
                            dans un format technologique structuré et couramment utilisé, tel que CSV ou JSON.
                        </li>
                    </List>
                    <p>
                        Pour exercer ces droits ou poser une question, écrivez au responsable
                        (ci-dessus). Si vous n'êtes pas satisfait de la réponse, vous pouvez vous
                        adresser à la Commission d'accès à l'information du Québec.
                    </p>
                </section>

                <div className="mt-8 flex justify-center">
                    <Link to="/login" className="font-bold text-primary-ink">
                        Retour à BetterSelf
                    </Link>
                </div>
            </Card>
        </main>
    );
}
