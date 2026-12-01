from dataclasses import dataclass
from html import escape

from betterself.core.config import settings
from betterself.core.email import Email

"""
Mise en page des courriels envoyés aux utilisateurs.

Chaque courriel part en deux versions : texte brut et HTML (logo, bouton). Le
client de courriel affiche la version HTML; la version texte sert aux clients
qui n'affichent pas le HTML et améliore la délivrabilité.

Le HTML suit les contraintes des clients de courriel : mise en page en tableaux,
styles en ligne, aucune feuille de style externe ni script. Le logo est une
image publique du site (frontend/public/email/logo.png) : certains clients la
masquent jusqu'à ce que l'utilisateur affiche les images, le texte reste donc
compréhensible sans elle.
"""

SIGNATURE = "L'équipe BetterSelf"

# Couleurs de l'application (frontend/src/index.css).
_BACKGROUND = "#F6F6F6"
_TEXT = "#374151"
_MUTED = "#6b7280"
_HEADING = "#111827"
# --primary-ink : le vert de remplissage n'offre pas assez de contraste avec du texte blanc.
_BUTTON = "#047857"
_ACCENT = "#10b981"
_FONT = "'Figtree', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"


@dataclass(frozen=True)
class Button:
    label: str
    url: str


def compose_email(
    to: str,
    subject: str,
    *,
    heading: str,
    paragraphs: list[str],
    button: Button | None = None,
    closing: list[str] | None = None,
) -> Email:
    closing = closing or []
    return Email(
        to=to,
        subject=subject,
        text=_render_text(paragraphs, button, closing),
        html=_render_html(subject, heading, paragraphs, button, closing),
    )


def _render_text(paragraphs: list[str], button: Button | None, closing: list[str]) -> str:
    blocks = ["Bonjour,", *paragraphs]
    if button:
        blocks.append(button.url)
    blocks += [*closing, SIGNATURE]
    return "\n\n".join(blocks)


def _paragraph(text: str, color: str = _TEXT, size: int = 16) -> str:
    # Les retours à la ligne du texte (ex. résumé des conditions) sont conservés.
    # Espace insécable avant « : » : le deux-points ne commence jamais une ligne.
    content = escape(text).replace(" :", "&nbsp;:").replace("\n", "<br>")
    return (
        f'<p style="margin:0 0 16px;font-family:{_FONT};font-size:{size}px;'
        f'line-height:1.6;color:{color};">{content}</p>'
    )


def _button(button: Button) -> str:
    url = escape(button.url, quote=True)
    return f"""
<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:8px 0 24px;">
  <tr>
    <td style="border-radius:999px;background:{_BUTTON};">
      <a href="{url}" target="_blank" style="display:inline-block;padding:14px 28px;font-family:{_FONT};font-size:16px;font-weight:600;color:#ffffff;text-decoration:none;border-radius:999px;">{escape(button.label)}</a>
    </td>
  </tr>
</table>
<p style="margin:0 0 16px;font-family:{_FONT};font-size:13px;line-height:1.5;color:{_MUTED};">
  Le bouton ne fonctionne pas? Copiez ce lien dans votre navigateur :<br>
  <a href="{url}" target="_blank" style="color:{_BUTTON};word-break:break-all;">{escape(button.url)}</a>
</p>"""


def _reply_note() -> str:
    if settings.mail_reply_to:
        return "Une question? Répondez simplement à ce courriel."
    return "Ce courriel automatique concerne votre compte : inutile d'y répondre."


def _render_html(
    subject: str,
    heading: str,
    paragraphs: list[str],
    button: Button | None,
    closing: list[str],
) -> str:
    site = settings.frontend_url
    logo = escape(f"{site}/email/logo.png", quote=True)
    # Aperçu affiché par la boîte de réception à côté du sujet, invisible dans le courriel.
    preheader = escape(paragraphs[0]) if paragraphs else ""
    body = "".join(_paragraph(text) for text in ["Bonjour,", *paragraphs])
    if button:
        body += _button(button)
    body += "".join(_paragraph(text, _MUTED, 14) for text in closing)
    body += _paragraph(SIGNATURE)

    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{escape(subject)}</title>
</head>
<body style="margin:0;padding:0;background:{_BACKGROUND};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{preheader}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{_BACKGROUND};">
  <tr>
    <td align="center" style="padding:32px 16px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:560px;">
        <tr>
          <td align="center" style="padding:0 0 20px;">
            <a href="{escape(site, quote=True)}" target="_blank" style="text-decoration:none;">
              <img src="{logo}" width="72" height="72" alt="BetterSelf" style="display:block;border:0;width:72px;height:72px;">
            </a>
          </td>
        </tr>
        <tr>
          <td style="background:#ffffff;border-radius:16px;border-top:4px solid {_ACCENT};padding:28px 24px 12px;">
            <h1 style="margin:0 0 20px;font-family:'Poppins', {_FONT};font-size:22px;line-height:1.3;font-weight:600;color:{_HEADING};">{escape(heading)}</h1>
            {body}
          </td>
        </tr>
        <tr>
          <td align="center" style="padding:20px 16px 0;font-family:{_FONT};font-size:12px;line-height:1.5;color:{_MUTED};">
            BetterSelf · Suivi nutritionnel et objectifs<br>
            <a href="{escape(site, quote=True)}" target="_blank" style="color:{_MUTED};">{escape(site.removeprefix("https://").removeprefix("http://"))}</a><br>
            {_reply_note()}
          </td>
        </tr>
      </table>
    </td>
  </tr>
</table>
</body>
</html>"""
