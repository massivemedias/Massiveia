"""
Massive IA - Theme Gradio custom
Reproduit le design system de massivemedias.com (vibrant/dark mode).
Palette : purple deep + magenta + gold accents.
Font : Space Grotesk (headings) + system font (body).
"""

from __future__ import annotations

import gradio as gr
from gradio.themes.base import Base
from gradio.themes.utils import colors, fonts, sizes


class MassiveTheme(Base):
    """Theme dark inspiré de massivemedias.com."""

    def __init__(self):
        # Palette Massive Medias
        massive_purple = colors.Color(
            c50="#F8F5FC",
            c100="#E8D4FF",
            c200="#D9CCE8",
            c300="#B89CDB",
            c400="#9B8DB0",
            c500="#8100D1",
            c600="#6A20C0",
            c700="#390071",
            c800="#370078",
            c900="#1E0044",
            c950="#0D0020",
        )

        massive_magenta = colors.Color(
            c50="#FFF0F6",
            c100="#FFD6E8",
            c200="#FFB3D4",
            c300="#FF8CBE",
            c400="#FF52A0",
            c500="#FF52A0",
            c600="#E8007A",
            c700="#C00066",
            c800="#8C004D",
            c900="#5C0033",
            c950="#3D0022",
        )

        super().__init__(
            primary_hue=massive_magenta,
            secondary_hue=massive_purple,
            neutral_hue=massive_purple,
            font=(
                fonts.GoogleFont("Space Grotesk"),
                "system-ui",
                "-apple-system",
                "sans-serif",
            ),
            font_mono=(
                fonts.GoogleFont("JetBrains Mono"),
                "ui-monospace",
                "monospace",
            ),
        )

        self.set(
            # === Background ===
            body_background_fill="#1E0044",
            body_background_fill_dark="#1E0044",

            # === Blocks / Cards ===
            block_background_fill="rgba(255, 255, 255, 0.04)",
            block_background_fill_dark="rgba(255, 255, 255, 0.04)",
            block_border_color="rgba(255, 82, 160, 0.15)",
            block_border_color_dark="rgba(255, 82, 160, 0.15)",
            block_border_width="1px",
            block_label_background_fill="rgba(61, 0, 121, 0.6)",
            block_label_background_fill_dark="rgba(61, 0, 121, 0.6)",
            block_label_text_color="#E8D4FF",
            block_label_text_color_dark="#E8D4FF",
            block_shadow="0 4px 24px rgba(0, 0, 0, 0.2)",
            block_shadow_dark="0 4px 24px rgba(0, 0, 0, 0.2)",
            block_title_text_color="#FFFFFF",
            block_title_text_color_dark="#FFFFFF",

            # === Boutons Primary (Magenta) ===
            button_primary_background_fill="linear-gradient(135deg, #FF52A0 0%, #A348FE 100%)",
            button_primary_background_fill_dark="linear-gradient(135deg, #FF52A0 0%, #A348FE 100%)",
            button_primary_background_fill_hover="linear-gradient(135deg, #FF6DB5 0%, #B86BFF 100%)",
            button_primary_background_fill_hover_dark="linear-gradient(135deg, #FF6DB5 0%, #B86BFF 100%)",
            button_primary_text_color="#FFFFFF",
            button_primary_text_color_dark="#FFFFFF",
            button_primary_border_color="transparent",
            button_primary_border_color_dark="transparent",
            button_primary_shadow="0 4px 20px rgba(255, 82, 160, 0.35)",

            # === Boutons Secondary ===
            button_secondary_background_fill="rgba(255, 82, 160, 0.1)",
            button_secondary_background_fill_dark="rgba(255, 82, 160, 0.1)",
            button_secondary_background_fill_hover="rgba(255, 82, 160, 0.2)",
            button_secondary_background_fill_hover_dark="rgba(255, 82, 160, 0.2)",
            button_secondary_text_color="#FF52A0",
            button_secondary_text_color_dark="#FF52A0",
            button_secondary_border_color="rgba(255, 82, 160, 0.35)",
            button_secondary_border_color_dark="rgba(255, 82, 160, 0.35)",

            # === Inputs ===
            input_background_fill="rgba(61, 0, 121, 0.5)",
            input_background_fill_dark="rgba(61, 0, 121, 0.5)",
            input_border_color="rgba(255, 255, 255, 0.08)",
            input_border_color_dark="rgba(255, 255, 255, 0.08)",
            input_border_color_focus="rgba(255, 82, 160, 0.5)",
            input_border_color_focus_dark="rgba(255, 82, 160, 0.5)",
            input_placeholder_color="#9B8DB0",
            input_placeholder_color_dark="#9B8DB0",

            # === Texte ===
            body_text_color="#E8D4FF",
            body_text_color_dark="#E8D4FF",
            body_text_color_subdued="#B89CDB",
            body_text_color_subdued_dark="#B89CDB",

            # === Spacing / Radius ===
            block_radius="12px",
            container_radius="16px",
            input_radius="8px",
            button_large_radius="12px",

            # === Shadows ===
            shadow_spread="0px",
        )


def get_massive_theme() -> MassiveTheme:
    """Retourne le theme Massive IA."""
    return MassiveTheme()


# CSS additionnel pour les elements que Gradio ne couvre pas via le theme
MASSIVE_CSS = """
/* === Header global === */
.gradio-container {
    background: #1E0044 !important;
    max-width: 100% !important;
}

/* === Titre principal === */
h1 {
    background: linear-gradient(135deg, #FF52A0 0%, #FFCC00 50%, #A348FE 100%) !important;
    -webkit-background-clip: text !important;
    -webkit-text-fill-color: transparent !important;
    background-clip: text !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 700 !important;
    font-size: 2.2rem !important;
    letter-spacing: -0.02em !important;
}

/* === Sous-titres === */
h3 {
    color: #FFFFFF !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 600 !important;
}

/* === Onglets === */
.tab-nav button {
    color: rgba(255, 255, 255, 0.6) !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 500 !important;
    font-size: 1rem !important;
    border: none !important;
    background: transparent !important;
    padding: 12px 24px !important;
    transition: all 0.3s ease !important;
}

.tab-nav button.selected {
    color: #FF52A0 !important;
    border-bottom: 2px solid #FF52A0 !important;
    background: rgba(255, 82, 160, 0.08) !important;
}

.tab-nav button:hover:not(.selected) {
    color: rgba(255, 255, 255, 0.9) !important;
    background: rgba(255, 255, 255, 0.05) !important;
}

/* === Cards glass effect === */
.block {
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
}

/* === Chatbot === */
.chatbot .message.user {
    background: linear-gradient(135deg, rgba(255, 82, 160, 0.15), rgba(163, 72, 254, 0.15)) !important;
    border: 1px solid rgba(255, 82, 160, 0.2) !important;
    border-radius: 16px 16px 4px 16px !important;
}

.chatbot .message.bot {
    background: rgba(255, 255, 255, 0.04) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 16px 16px 16px 4px !important;
}

/* === Bouton gold accent === */
.primary-btn, button.primary {
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 600 !important;
    letter-spacing: 0.02em !important;
    text-transform: none !important;
}

/* === Slider === */
input[type="range"] {
    accent-color: #FF52A0 !important;
}

/* === Checkbox === */
input[type="checkbox"]:checked {
    accent-color: #FF52A0 !important;
}

/* === Footer === */
footer {
    display: none !important;
}

/* === Scrollbar === */
::-webkit-scrollbar {
    width: 8px;
}
::-webkit-scrollbar-track {
    background: #3A0080;
}
::-webkit-scrollbar-thumb {
    background: #6A20C0;
    border-radius: 4px;
}
::-webkit-scrollbar-thumb:hover {
    background: #FF52A0;
}

/* === Status badges === */
.json-holder {
    background: rgba(61, 0, 121, 0.4) !important;
    border: 1px solid rgba(255, 82, 160, 0.15) !important;
    border-radius: 12px !important;
}

/* === Upload area === */
.upload-container {
    border: 2px dashed rgba(255, 82, 160, 0.3) !important;
    border-radius: 12px !important;
    background: rgba(61, 0, 121, 0.2) !important;
}

.upload-container:hover {
    border-color: rgba(255, 82, 160, 0.6) !important;
    background: rgba(61, 0, 121, 0.3) !important;
}
"""
