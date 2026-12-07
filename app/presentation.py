"""Formatação de nomes na interface, sem alterar os registros importados."""
DISPLAY_NAMES = {
    'BETANIA': 'Betânia do Piauí',
    'IPIRANGA': 'Ipiranga do Piauí',
}


def municipality_name(value):
    if value in DISPLAY_NAMES:
        return DISPLAY_NAMES[value]
    return ' '.join(word.lower() if word.lower() in {'do', 'dos', 'da', 'das', 'de'}
                    else word.title() for word in value.split())
