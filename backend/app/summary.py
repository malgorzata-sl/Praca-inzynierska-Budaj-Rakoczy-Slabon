import os

from google import genai
from google.genai import errors, types

MODEL = "gemini-4-hydrogen"

INSTRUCTIONS = """Piszesz krótkie podsumowanie składu kosmetyku dla użytkownika aplikacji.
Dostajesz rodzaj produktu i listę składników. Przy każdym składniku są oficjalne funkcje (po angielsku, z prawa UE) i kolor przypisany przez aplikację.

Zasady:
- Pisz po polsku, prostym językiem, 3-4 zdania w jednym akapicie, bez list, nagłówków i formatowania.
- Opieraj się wyłącznie na podanych danych. Nie dopisuj właściwości, działania ani informacji naukowych, których w nich nie ma.
- Na podstawie funkcji składników opisz, jaki to produkt (np. nawilżający, natłuszczający, myjący, perfumowany). Nazwy funkcji podawaj po polsku.
- Wymień składniki z kolorem żółtym lub pomarańczowym i podaj powód, jeśli jest w danych.
- Składniki z kolorem szarym nie mają danych w bazie, więc nie zgaduj, czym są.
- Nie wystawiaj oceny ani punktów, nie oceniaj, czy produkt jest dobry czy zły, i nie dawaj porad medycznych."""

COLOR_NAMES = {
    "safe": "zielony (korzystny lub neutralny)",
    "caution": "żółty (warto zwrócić uwagę)",
    "harmful": "pomarańczowy (potencjalnie problematyczny)",
    "unknown": "szary (brak danych)",
}


class SummaryUnavailable(Exception):
    pass


def describe_product(category: str | None, is_leave_on: bool) -> str:
    usage = "zostaje na skórze" if is_leave_on else "spłukiwany"
    if category:
        return f"{category} ({usage})"
    return f"produkt {usage}"


def build_prompt(product: str, ingredients: list[dict]) -> str:
    lines = [f"Rodzaj produktu: {product}", "Składniki w kolejności z etykiety:"]
    for ingredient in ingredients:
        line = (
            f"- {ingredient['name']}; funkcje: {ingredient['role'] or 'brak danych'}; "
            f"kolor: {COLOR_NAMES[ingredient['level']]}"
        )
        if ingredient["description"]:
            line += f"; powód koloru: {ingredient['description']}"
        lines.append(line)
    return "\n".join(lines)


def generate_summary(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise SummaryUnavailable("GEMINI_API_KEY is not set in backend/.env")
    try:
        with genai.Client(api_key=api_key) as client:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(system_instruction=INSTRUCTIONS),
            )
    except errors.APIError as error:
        raise SummaryUnavailable(f"Gemini API error: {error.code}") from error
    if not response.text:
        raise SummaryUnavailable("Gemini returned an empty summary")
    return response.text.strip()
