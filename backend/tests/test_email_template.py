from betterself.core.config import settings
from betterself.core.email_template import Button, compose_email
from betterself.services.email_verification_service import build_verification_email


# Les deux versions contiennent le lien; le HTML contient aussi le logo et le bouton.
def test_verification_email_has_text_and_html():
    email = build_verification_email("test@example.com", "abc123")
    link = f"{settings.frontend_url}/verify-email?token=abc123"

    assert link in email.text
    assert email.html is not None
    assert f'href="{link}"' in email.html
    assert f"{settings.frontend_url}/email/logo.png" in email.html
    assert "Confirmer mon adresse" in email.html


# Le texte inséré dans le HTML (ex. résumé des conditions) est échappé.
def test_html_escapes_content():
    email = compose_email(
        "test@example.com",
        "Sujet",
        heading="Titre <b>",
        paragraphs=["<script>alert(1)</script>\nligne 2"],
        button=Button("Ouvrir", "https://exemple.com/?a=1&b=2"),
    )

    assert "<script>" not in email.html
    assert "&lt;script&gt;" in email.html
    assert "ligne 2" in email.text and "<br>ligne 2" in email.html
    assert 'href="https://exemple.com/?a=1&amp;b=2"' in email.html
    assert "Titre &lt;b&gt;" in email.html
