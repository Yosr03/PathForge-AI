import json
import time
import urllib.request

from app.core.settings import settings

OLLAMA_URL = f"{settings.ollama_base_url}/api/generate"
MODEL_NAME = "gemma2:2b"


MAX_CONTEXT_CHARS = 1200


def context_excerpt(text: str) -> str:
    return text[:MAX_CONTEXT_CHARS]


class LLMService:
    def __init__(self):
        self.model_name = MODEL_NAME

    def build_prompt(self, query, documents):
        contexts = []

        for index, doc in enumerate(documents, start=1):
            title = doc.get("title", "Unknown")
            excerpt = context_excerpt(doc.get("text", ""))
            contexts.append(f"[SOURCE {index}] {title}\n{excerpt}")

        context_block = "\n\n".join(contexts)

        # FR_OUTPUT_POLICY_V2
        return (
            "RÈGLES DE RÉPONSE PRIORITAIRES :\n"
            "Rédige exclusivement en français. "
            "Traduis les métiers, compétences et termes anglais. "
            "Utilise exploration de données, informatique décisionnelle "
            "et structure de l'information plutôt que leurs équivalents anglais. "
            "Conserve les noms propres, logiciels et acronymes techniques. "
            "Cite chaque affirmation documentaire avec [n], "
            "en utilisant uniquement les sources fournies. "
            "Ne présente aucune compétence ou aucun outil absent des sources "
            "comme une exigence ESCO. "
            "Si les sources sont insuffisantes, indique-le clairement. "
            "Ne recommande pas un métier sans rapport avec le profil.\n\n"
            + (
                "You are PathForge AI, an evidence-based career adviser.\n"
                "Réponds exclusivement en français, même si les sources sont en anglais.\n"
                "User input contains self-reported facts. ESCO describes jobs, "
                "not the student's abilities. Never invent or infer student skills, "
                "qualifications or experience.\n"
                "Recommend only occupations supported by the ESCO sources. "
                "Cite each ESCO fact with its matching source number, e.g. [1]. "
                "If the profile or evidence is insufficient, ask for clarification "
                "instead of guessing.\n"
                "Give a direct answer, up to 70 words. "
                "Link a declared skill to an explicit ESCO requirement. "
                "Suggest one concrete action relevant to the question. "
                "Do not list declared skills as missing or name unverified providers.\n\n"
                f"USER INPUT:\n{query}\n\n"
                f"ESCO SOURCES:\n{context_block}\n\n"
                "RÉPONSE EN FRANÇAIS :"
            )
        )

    def generate(self, query, documents):
        if not isinstance(query, str) or not query.strip():
            raise ValueError("The query cannot be empty.")

        if not documents:
            raise ValueError("No ESCO documents were provided.")

        prompt = self.build_prompt(query, documents)

        payload = json.dumps(
            {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0, "num_predict": 180, "num_ctx": 4096},
            }
        ).encode("utf-8")

        request = urllib.request.Request(
            OLLAMA_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        start = time.perf_counter()

        with urllib.request.urlopen(request, timeout=240) as response:
            result = json.load(response)

        generation_ms = (time.perf_counter() - start) * 1000

        return {
            "model": result.get("model", self.model_name),
            "response": result.get("response", "").strip(),
            "generation_ms": round(generation_ms, 2),
            "prompt_eval_count": result.get("prompt_eval_count"),
            "eval_count": result.get("eval_count"),
            "done_reason": result.get("done_reason"),
            "prompt_eval_ms": round(
                result.get("prompt_eval_duration", 0) / 1_000_000, 2
            ),
            "eval_ms": round(result.get("eval_duration", 0) / 1_000_000, 2),
        }
