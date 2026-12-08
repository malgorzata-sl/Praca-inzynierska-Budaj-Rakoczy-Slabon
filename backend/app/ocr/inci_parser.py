import re
from difflib import SequenceMatcher, get_close_matches


class INCIParser:
    HEADER_REGEX = re.compile(
        r"(?:^|\b)(?:ingr[ei]d[ie]*nts?|sk[łlti1]adniki|sk[łlti1]ad|inci)"
        r"(?:\s*[/\|]\s*(?:ingr[ei]d[ie]*nts?|sk[łlti1]adniki|sk[łlti1]ad|inci))*"
        r"(?:\s*\([^)]*\))?\s*[:;\-\.]?\s*",
        re.IGNORECASE,
    )

    FOOTER_REGEX = re.compile(
        r"(?:\(?\s*f\.?\s*i\.?\s*l\.?\s*[a-z0-9/]+\)?|"
        r"\b(?:infolinia|wyprodukowano|producent|dystrybutor|masa netto|objętość|najlepiej zużyć|batch|ref\.|made in)\b|"
        r"\b\d+\s*(?:ml|g|fl\.?\s*oz)\b).*",
        re.IGNORECASE | re.DOTALL,
    )

    CHEMICAL_HYPHEN_PREFIX = re.compile(
        r"(?:^|[\s\-])(?:\d+|di|tri|tetra|penta|hexa|hepta|octa|nona|deca|bis|tris|tetrakis|"
        r"alpha|beta|gamma|delta|omega|cis|trans|ortho|meta|para|tert|sec|iso|neo|n|o|p|t|d|l|dl)-$",
        re.IGNORECASE,
    )

    #Prefiksy chemiczne
    GLUED_PREFIX_SPLIT = re.compile(
        r"\s+(?=(?:C\d{1,2}-\d{1,2}|PEG-\d+|PPG-\d+|CI\s*\d{5})\b)"
    )

    def __init__(self, knowledge_base: dict):
        self.kb = {k.upper(): v for k, v in knowledge_base.items()}
        self.known_ingredients = list(self.kb.keys())

    def _canonical(self, key: str) -> str:
        """Nazwa INCI z bazy dla klucza znalezionego w bazie wiedzy (klucz może być aliasem)."""
        info = self.kb.get(key)
        if isinstance(info, dict) and info.get("inci_name"):
            return info["inci_name"]
        return key

    def _join_ocr_lines(self, ocr_lines: list[dict]) -> str:
        """Łączy linie z OCR, usuwając myślniki przeniesienia i scalając słowa ucięte na krawędzi."""
        merged = ""
        for item in ocr_lines:
            part = item["text"].strip()
            if not part:
                continue
            if not merged:
                merged = part
                continue

            if merged.endswith("-"):
                if self.CHEMICAL_HYPHEN_PREFIX.search(merged) or re.match(r"^\d", part):
                    merged += part
                else:
                    merged = merged[:-1] + part
            elif merged.endswith("(") or part.startswith((")", "-", ",", ".", ";", ":")):
                merged += part
            elif merged[-1].isalpha() and part[0].islower():
                merged += part
            else:
                merged += "\n" + part

        return merged

    def _restore_missing_spaces(self, text: str) -> str:
        """Przywraca spacje w sklejonych wyrazach przed zamianą na wielkie litery (np. CetearylAlcohol -> Cetearyl Alcohol)."""
        # Mała litera po której następuje wielka
        text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
        # Cyfra po której następuje wyraz
        text = re.sub(r"(?<=\d)(?=[A-Za-z]{2,})", " ", text)
        # Litera po której następuje kod
        text = re.sub(r"(?<=[a-zA-Z])(?=C\d{1,2}-\d{1,2}\b)", " ", text)
        return text

    DOT_SEPARATOR = re.compile(r"\s+[A-ZĄĆĘŁŃÓŚŹŻ0-9]{2,}")

    def _split_outside_parentheses(self, text: str) -> list[str]:
        """Dzieli po , ; • · oraz po kropce przed wielką literą, ale nie w środku nawiasów:
        'PARFUM (FRAGRANCE, LIMONENE)' zostaje jednym składnikiem."""
        parts, buffer, depth = [], [], 0
        for index, char in enumerate(text):
            if char == "(":
                depth += 1
            elif char == ")":
                depth = max(0, depth - 1)
            is_separator = depth == 0 and (
                char in ",;•·"
                or (char == "." and self.DOT_SEPARATOR.match(text, index + 1))
            )
            if is_separator:
                parts.append("".join(buffer))
                buffer = []
            else:
                buffer.append(char)
        parts.append("".join(buffer))
        return [part for part in parts if part.strip()]

    def _normalize_token(self, token: str) -> str:
        item = token.replace("<NUM_COMMA>", ",").strip(" .:-*•\t\n")
        item = self.HEADER_REGEX.sub("", item).strip(" .:-*")
        item = re.sub(r"^[^:(]{2,25}:\s*", "", item)
        item = self._restore_missing_spaces(item)
        return re.sub(r"\s+", " ", item).upper()

    def _is_exact_in_kb(self, token: str) -> bool:
        for cand in self._extract_candidates(token):
            if self._normalize_ocr_typos(cand) in self.kb:
                return True
        return False

    def _is_known_or_strong_fuzzy(self, token: str) -> bool:
        if self._is_exact_in_kb(token):
            return True
        if len(token) < 5:
            return False
        length_filtered = [n for n in self.known_ingredients if abs(len(n) - len(token)) <= 1]
        return bool(get_close_matches(token, length_filtered, n=1, cutoff=0.86))

    def _split_glued_ingredients(self, token: str) -> list[str]:
        """Rozdziela dwa składniki sklejone przez brak przecinka w odczycie OCR."""
        #Podział przed prefiksami chemicznymi w środku ciągu
        parts = [p.strip() for p in self.GLUED_PREFIX_SPLIT.split(token) if len(p.strip()) > 1]
        if len(parts) > 1:
            result = []
            for p in parts:
                result.extend(self._split_glued_ingredients(p))
            return result

        if self._is_exact_in_kb(token):
            return [token]

        #Czy sklejenie dwóch wielowyrazowych składników z bazy daje dopasowanie po przecięciu
        words = token.split()
        if len(words) >= 2:
            for idx in range(1, len(words)):
                left = " ".join(words[:idx])
                right = " ".join(words[idx:])
                if self._is_known_or_strong_fuzzy(left) and self._is_known_or_strong_fuzzy(right):
                    return [left] + self._split_glued_ingredients(right)

        return [token]

    def parse_text(self, text: str) -> list[str]:
        """Dzieli sam tekst (np. poprawiony ręcznie przez użytkownika) na składniki, bez OCR."""
        lines = [{"text": line, "confidence": 1.0} for line in text.splitlines() if line.strip()]
        return self.clean_and_split(lines)[0]

    def clean_and_split(self, ocr_lines: list[dict]) -> tuple[list[str], float]:
        if not ocr_lines:
            return [], 0.0

        avg_conf = sum(item["confidence"] for item in ocr_lines) / len(ocr_lines)
        full_text = self._join_ocr_lines(ocr_lines)

        # 1. Odcięcie nagłówka
        matches = list(self.HEADER_REGEX.finditer(full_text))
        if matches:
            ingredients_text = full_text[matches[0].end():]
        else:
            ingredients_text = full_text

        # 2. Odcięcie stopki etykiety
        ingredients_text = self.FOOTER_REGEX.sub("", ingredients_text)
        end_period = re.search(r"(?<![A-Z0-9])\.\s*(?:\n|$)", ingredients_text)
        if end_period:
            ingredients_text = ingredients_text[:end_period.start()]

        # 3. Ochrona przecinków wewnątrz związków
        ingredients_text = re.sub(r"(\d)[,\.](\d)", r"\1<NUM_COMMA>\2", ingredients_text)

        # 3b. OCR czasem czyta przecinki jako kropki: bez przecinków, za to z wieloma ". " traktujemy kropkę jak separator
        if ingredients_text.count(",") < 2 and len(re.findall(r"\.\s+[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż0-9]", ingredients_text)) >= 3:
            ingredients_text = re.sub(r"\.\s+(?=[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż0-9])", ", ", ingredients_text)

        # 4. Podział po przecinkach, średnikach itp. (tylko poza nawiasami)
        if ingredients_text.count("(") != ingredients_text.count(")"):
            # OCR zgubił nawias - bez tego cała reszta listy skleiłaby się w jeden składnik
            ingredients_text = ingredients_text.replace("(", " ").replace(")", " ")
        raw_tokens = self._split_outside_parentheses(ingredients_text)

        preliminary_list = []
        for raw_token in raw_tokens:
            if "\n" in raw_token:
                with_space = self._normalize_token(raw_token.replace("\n", " "))
                no_space = self._normalize_token(raw_token.replace("\n", ""))
                line_parts = [self._normalize_token(p) for p in raw_token.split("\n") if self._normalize_token(p)]

                if self._is_exact_in_kb(no_space):
                    preliminary_list.append(no_space)
                    continue

                if len(line_parts) > 1 and not self._is_exact_in_kb(with_space):
                    if all(self._is_exact_in_kb(p) for p in line_parts):
                        preliminary_list.extend(p for p in line_parts if len(p) > 1)
                        continue

                if len(with_space) > 1:
                    preliminary_list.append(with_space)
                continue

            item = self._normalize_token(raw_token)
            if len(item) > 1:
                preliminary_list.append(item)

        # 5. Finalne rozdzielenie składników, przy których OCR pominął przecinek
        cleaned_list = []
        for item in preliminary_list:
            cleaned_list.extend(self._split_glued_ingredients(item))

        return cleaned_list, round(avg_conf, 4)

    def _normalize_ocr_typos(self, text: str) -> str:
        if not text.startswith("CI "):
            text = re.sub(r"(?<=[A-Z])0(?=[A-Z])", "O", text)
            text = re.sub(r"(?<=[A-Z])1(?=[A-Z])", "I", text)
        return text

    def _extract_candidates(self, raw: str) -> list[str]:
        candidates = []

        def add_variants(text: str) -> None:
            text = text.strip()
            if not text:
                return
            if text not in candidates:
                candidates.append(text)

            spaced_digits = re.sub(r"(?<=\d)(?=[A-Z]{2,})", " ", text)
            if spaced_digits != text and spaced_digits not in candidates:
                candidates.append(spaced_digits)

            if "-" in text:
                no_hyphen = text.replace("-", "")
                if no_hyphen not in candidates:
                    candidates.append(no_hyphen)

            without_parens = re.sub(r"\s*\([^)]*\)\s*", " ", text).strip()
            without_parens = re.sub(r"\s+", " ", without_parens)
            if without_parens and without_parens not in candidates:
                candidates.append(without_parens)

            paren_match = re.match(r"^.*?\(([^)]+)\)\s*$", text)
            if paren_match:
                inside = paren_match.group(1).strip()
                if inside and inside not in candidates:
                    candidates.append(inside)

        add_variants(raw)

        if "/" in raw:
            for part in raw.split("/"):
                add_variants(part)

        return candidates

    @staticmethod
    def _similarity(detected: str, matched: str) -> float:
        """Pewność dopasowania rozmytego (0-1), zawsze poniżej 1.0, bo 1.0 oznacza dokładne dopasowanie."""
        return min(0.99, round(SequenceMatcher(None, detected, matched).ratio(), 2))

    @staticmethod
    def _numbers_compatible(detected: str, db_name: str) -> bool:
        """Jeśli nazwa w bazie zawiera numer (CI 77891, PEG-40), odczytany numer musi być identyczny."""
        db_numbers = re.findall(r"\d+", db_name)
        return not db_numbers or db_numbers == re.findall(r"\d+", detected)

    def _find_prefix_match(self, cand: str) -> str | None:
        """Dopasowuje składniki, którym OCR uciął końcówki wyrazów (np. 'CETY PALMITATE' -> 'CETYL PALMITATE')."""
        cand_words = cand.split()
        if not cand_words:
            return None

        best_match = None
        best_ratio = 0.0

        for db_name in self.known_ingredients:
            db_words = db_name.split()
            if len(cand_words) != len(db_words):
                continue

            # Każde słowo z OCR musi być początkiem (prefiksem) odpowiadającego słowa w bazie
            if all(
                len(cw) >= 3 and dw.startswith(cw)
                for cw, dw in zip(cand_words, db_words)
            ):
                coverage = len(cand) / len(db_name)
                if coverage >= 0.75 and coverage > best_ratio:
                    best_ratio = coverage
                    best_match = db_name

        return best_match

    def match_names(self, names: list[str]) -> list[dict]:
        """
        Dopasowuje nazwy podane w dowolnej formie (np. wpisane ręcznie: 'Glycerol', 'aqua').
        Normalizuje je tak jak parser, zachowuje kolejność i liczbę elementów, a puste nazwy
        oznacza jako 'unknown'. Pole 'detected' zostaje takie, jak podał użytkownik.
        """
        normalized = [self._normalize_token(name) for name in names]
        matched_by_index = iter(self.match_with_database([name for name in normalized if name]))
        results = []
        for original, name in zip(names, normalized):
            if name:
                result = next(matched_by_index)
                result["detected"] = original
            else:
                result = {
                    "detected": original,
                    "matched_inci": None,
                    "match_type": "unknown",
                    "confidence": None,
                    "info": None,
                }
            results.append(result)
        return results

    def match_with_database(self, raw_ingredients: list[str]) -> list[dict]:
        matched_results = []

        for raw in raw_ingredients:
            candidates = self._extract_candidates(raw)
            found = False

            # 1. Dokładne dopasowanie (exact)
            for cand in candidates:
                norm_cand = self._normalize_ocr_typos(cand)
                if norm_cand not in self.kb and norm_cand + "." in self.kb:
                    norm_cand += "."
                if norm_cand in self.kb:
                    matched_results.append({
                        "detected": raw,
                        "matched_inci": self._canonical(norm_cand),
                        "match_type": "exact",
                        "confidence": 1.0,
                        "info": self.kb[norm_cand],
                    })
                    found = True
                    break

            if found:
                continue

            best_cand = self._normalize_ocr_typos(candidates[1] if len(candidates) > 1 else candidates[0])

            # 2. Dopasowanie uciętych końcówek wyrazów
            prefix_match = self._find_prefix_match(best_cand)
            if prefix_match:
                matched_results.append({
                    "detected": raw,
                    "matched_inci": self._canonical(prefix_match),
                    "match_type": "fuzzy",
                    "confidence": self._similarity(best_cand, prefix_match),
                    "info": self.kb[prefix_match],
                })
                continue

            # 3. Standardowe dopasowanie rozmyte (literówki w środku wyrazu)
            length_filtered = [
                name for name in self.known_ingredients
                if abs(len(name) - len(best_cand)) <= 4
            ]
            close = [
                name for name in get_close_matches(best_cand, length_filtered, n=5, cutoff=0.78)
                if self._numbers_compatible(best_cand, name)
            ][:1]

            if close:
                best_match = close[0]
                matched_results.append({
                    "detected": raw,
                    "matched_inci": self._canonical(best_match),
                    "match_type": "fuzzy",
                    "confidence": self._similarity(best_cand, best_match),
                    "info": self.kb[best_match],
                })
            else:
                matched_results.append({
                    "detected": raw,
                    "matched_inci": None,
                    "match_type": "unknown",
                    "confidence": None,
                    "info": None,
                })

        return matched_results