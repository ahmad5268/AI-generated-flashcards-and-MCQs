import re
from typing import List


def chunk_text(text: str, max_words=750) -> List[str]:
    from nltk.tokenize import sent_tokenize
    sentences = sent_tokenize(text)
    chunks = []
    current_chunk = ""
    current_count = 0

    for sent in sentences:
        words = sent.split()
        if current_count + len(words) <= max_words:
            current_chunk += " " + sent
            current_count += len(words)
        else:
            chunks.append(current_chunk.strip())
            current_chunk = sent
            current_count = len(words)
    if current_chunk:
        chunks.append(current_chunk.strip())
    return chunks

# Unicode superscript and subscript maps (including minus, letters, etc.)
SUPERSCRIPT_MAP = str.maketrans(
    "0123456789+-=()nijkabderstABDEGHIJKLMNOPRTUVWcfoxyzghlmu",
    "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱʲᵏᵃᵇᵈᵉʳˢᵗᴬᴮᴰᴱᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾᴿᵀᵁⱽᵂᶜᶠᵒˣʸᶻᵍʰˡᵐᵘ"
)
SUBSCRIPT_MAP = str.maketrans(
    "0123456789+-=()aeijorstuvxn",
    "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑᵢⱼₒᵣₛₜᵤᵥₓₙ"
)

# Map for Greek and scientific symbols (expand as needed)
SYMBOL_MAP = {
    # Math operators and relations
    '->': '→',
    '<-': '←',
    '<=': '≤',
    '>=': '≥',
    '!=': '≠',
    '+-': '±',
    '...': '…',
    'sqrt': '√',
    'infty': '∞',
    'approx': '≈',
    'propto': '∝',
    'neq': '≠',
    'equiv': '≡',
    'cdot': '⋅',
    'times': '×',
    'div': '÷',
    'subset': '⊂',
    'supset': '⊃',
    'subseteq': '⊆',
    'supseteq': '⊇',
    'perp': '⊥',
    'parallel': '∥',
    'angle': '∠',
    'deg': '°',
    'ohm': 'Ω',

    # Calculus and algebra
    'int': '∫',
    'sum': '∑',
    'prod': '∏',
    'partial': '∂',
    'nabla': '∇',

    # Greek letters (lowercase and uppercase)
    'alpha': 'α',
    'beta': 'β',
    'gamma': 'γ',
    'delta': 'δ',
    'epsilon': 'ε',
    'zeta': 'ζ',
    'eta': 'η',
    'theta': 'θ',
    'iota': 'ι',
    'kappa': 'κ',
    'lambda': 'λ',
    'mu': 'μ',
    'nu': 'ν',
    'xi': 'ξ',
    'omicron': 'ο',
    'pi': 'π',
    'rho': 'ρ',
    'sigma': 'σ',
    'tau': 'τ',
    'upsilon': 'υ',
    'phi': 'φ',
    'chi': 'χ',
    'psi': 'ψ',
    'omega': 'ω',

    'Alpha': 'Α',
    'Beta': 'Β',
    'Gamma': 'Γ',
    'Delta': 'Δ',
    'Epsilon': 'Ε',
    'Zeta': 'Ζ',
    'Eta': 'Η',
    'Theta': 'Θ',
    'Iota': 'Ι',
    'Kappa': 'Κ',
    'Lambda': 'Λ',
    'Mu': 'Μ',
    'Nu': 'Ν',
    'Xi': 'Ξ',
    'Omicron': 'Ο',
    'Pi': 'Π',
    'Rho': 'Ρ',
    'Sigma': 'Σ',
    'Tau': 'Τ',
    'Upsilon': 'Υ',
    'Phi': 'Φ',
    'Chi': 'Χ',
    'Psi': 'Ψ',
    'Omega': 'Ω',

    # Other common math/physics
    'hbar': 'ℏ',
    'bra': '⟨',
    'ket': '⟩',
    'dagger': '†',
    'ell': 'ℓ',
    'Re': 'ℜ',
    'Im': 'ℑ',
    'aleph': 'ℵ',
    'wp': '℘',
    'forall': '∀',
    'emptyset': '∅',
    'notin': '∉',
    'ni': '∋',
    'wedge': '∧',
    'vee': '∨',
    'cap': '∩',
    'cup': '∪',
    'oint': '∮',
    'sim': '∼',
    'simeq': '≃',
    'cong': '≅',
    'asymp': '≈',

    # Financial symbols
    'usd': '$',
    'eur': '€',
    'gbp': '£',
    'yen': '¥',
    'rs': '₨',
    'btc': '₿',
    'cent': '¢',

    # Units and constants
    'degC': '°C',
    'degF': '°F',
    'mol': 'mol',
    'Pa': 'Pa',
    'atm': 'atm',
    'Hz': 'Hz',
    'J': 'J',
    'N': 'N',
    'kg': 'kg',
    'm': 'm',
    'cm': 'cm',
    'mm': 'mm',
    'μm': 'µm',
    'nm': 'nm',
}

def format_scientific_text(text: str) -> str:
    # Scientific notation (e.g., 1.2e-5 → 1.2×10⁻⁵)
    text = re.sub(r'(\d+(?:\.\d+)?)e([+-]?\d+)',
                  lambda m: f"{m.group(1)}×10{m.group(2).translate(SUPERSCRIPT_MAP)}",
                  text, flags=re.IGNORECASE)

    # LaTeX-style superscripts/subscripts
    text = re.sub(r'([A-Za-z0-9α-ωΑ-Ω])\^\{([^{}]+)\}',
                  lambda m: m.group(1) + m.group(2).translate(SUPERSCRIPT_MAP), text)
    text = re.sub(r'([A-Za-z0-9α-ωΑ-Ω])_\{([^{}]+)\}',
                  lambda m: m.group(1) + m.group(2).translate(SUBSCRIPT_MAP), text)

    # Special: Combined chemical charge notation: CO_3^{2-}
    text = re.sub(r'([A-Za-z0-9]+)_\{(\d+)\}\^\{([+\-]?\d+)\}',
                  lambda m: m.group(1) + m.group(2).translate(SUBSCRIPT_MAP) + m.group(3).translate(SUPERSCRIPT_MAP), text)

    # Inline power notation: x^2
    text = re.sub(r'([A-Za-zα-ωΑ-Ω0-9\)])\^([A-Za-z0-9+\-]+)',
                  lambda m: m.group(1) + m.group(2).translate(SUPERSCRIPT_MAP), text)

    # Simple subscripts: H2O → H₂O
    text = re.sub(r'([A-Za-zα-ωΑ-Ω\)])(\d+)',
                  lambda m: m.group(1) + m.group(2).translate(SUBSCRIPT_MAP), text)

    # Single-character subscripts like x_0
    text = re.sub(r'([A-Za-zα-ωΑ-Ω])_([0-9aeijorstuvxnkgh])',
                  lambda m: m.group(1) + m.group(2).translate(SUBSCRIPT_MAP), text)

    # Replace math/Greek/etc. keywords using SYMBOL_MAP
    for k, v in SYMBOL_MAP.items():
        if k == 'int':
            text = re.sub(r'(?<!\w)int(?!\w)', v, text, flags=re.IGNORECASE)
        else:
            text = re.sub(rf'\b{re.escape(k)}\b', v, text, flags=re.IGNORECASE)

    # Recursively process inside $...$ if needed
    def latex_inline_replacer(match):
        return format_scientific_text(match.group(1))
    text = re.sub(r'\$([^$]+)\$', latex_inline_replacer, text)

    return text


def extract_formulas(text: str) -> List[str]:
    lines = text.split("\n")
    """
    Extracts mathematical formulas including:
    - Negative exponents (x⁻¹, y⁻²)
    - Unicode subscripts/superscripts (₀₁₂₃₄⁵₆₇₈₉⁰¹²³⁴⁵⁶₇₈₉⁻)
    - Greek letters (α-ω, Α-Ω)
    - Calculus (∂, ∇, ∮, etc.)
    - Linear algebra (⋅, ×, ⊗, etc.)
    - Relations (∼, ≅, ≡, etc.)
    - Operators (⊕, ⊖, ⊙, etc.)
    - Matrices/brackets ([], {}, ⟦⟧, etc.)
    """
    patterns = [
        # 1. Equations with assignments (x = ...)
        r'(?:^|\s)([A-Za-zα-ωΑ-Ω][\wα-ωΑ-Ω₀₁₂₃₄⁵₆₇₈₉⁰¹²³⁴⁵⁶₇₈₉⁻_]*\s*=[^=\n]+)',
        
        # 2. Standalone math expressions (now with ⁻ support)
        r'''(?:^|\s)((?:
            [\(\{\[]?  # Optional opening brackets
            [A-Za-zα-ωΑ-Ω0-9₀₁₂₃₄⁵₆₇₈₉⁰¹²³⁴⁵⁶₇₈₉⁻_]+  # Variables/numbers (added ⁻)
            (?:[\s+\-*/^×÷⋅⊙⊘⊕⊖⊗⊘=∼≅≈≡≠≤≥≪≫→⇒⇔∈∉⊆⊂∅∪∩∇∂∮∯∰∑∏]  # Operators
            [\(\{\[]?
            [A-Za-zα-ωΑ-Ω0-9₀₁₂₃₄⁵₆₇₈₉⁰¹²³⁴⁵⁶₇₈₉⁻_]+)+  # More vars/numbers (added ⁻)
            [\)\}\]]?  # Optional closing brackets
        ))''',
        
        # 3. Greek letters/standalone symbols
        r'(?:^|\s)([α-ωΑ-Ω∂∆∇∏∑∫∮∯∰⊕⊗⊙⊘→⇒⇔∈∉⊆⊂])',
        
        # 4. Vectors/matrices
        r'(?:\\vec\{[^}]+\}|\\mathbf\{[^}]+\}|[A-Za-zα-ωΑ-Ω]\s*→\s*[A-Za-zα-ωΑ-Ω])',
        
        # 5. LaTeX-style formulas ($...$)
        r'(\$[^$]+\$)'
    ]
    formulas = []
    for line in lines:
        line = line.strip()
        for pattern in patterns:
            matches = re.findall(pattern, line, re.VERBOSE)
            for match in matches:
                if isinstance(match, tuple):  # Handle capture groups
                    match = next(m for m in match if m)
                if match and len(match) >= 2:  # Minimum length check
                    formulas.append(match)
    return list(set(formulas))  # Remove duplicates