import dictionary from "./esco_localization_fr.json";

const occupations: Record<string, string> = dictionary.occupations;
const skills: Record<string, string> = dictionary.skills;

function normalize(value: string): string {
  return value
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .trim()
    .toLowerCase();
}

export function displayOccupation(value: string): string {
  return occupations[normalize(value)] ?? `${value} (anglais ESCO)`;
}

export function displaySkill(value: string): string {
  return skills[normalize(value)] ?? `${value} (anglais ESCO)`;
}

export function careerMatches(title: string, query: string): boolean {
  const normalized = normalize(query);
  return (
    normalize(title).includes(normalized) ||
    normalize(occupations[normalize(title)] ?? "").includes(normalized)
  );
}

const translations: Record<string, string> = {
  ...dictionary.terms,
  ...skills,
  ...occupations,
};

const escaped = Object.keys(translations)
  .sort((a, b) => b.length - a.length)
  .map(value => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));

const pattern = new RegExp(
  `(^|[^\\p{L}\\p{N}_])(${escaped.join("|")})(?=$|[^\\p{L}\\p{N}_])`,
  "giu"
);

export function localizeAssistantText(value: string): string {
  return value
    .split(/(```[\s\S]*?```|`[^`]*`|https?:\/\/[^\s)]+)/g)
    .map((part, index) =>
      index % 2
        ? part
        : part.replace(pattern, (match, prefix: string, term: string) =>
            prefix + (translations[term.toLowerCase()] ?? match.slice(prefix.length))
          )
    )
    .join("");
}
