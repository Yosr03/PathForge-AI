export interface Career {
  uri: string;
  title: string;
  source: string;
}

export interface SkillGapRequest {
  occupation_uri: string;
  skills: string[];
}

export interface SkillMatch {
  esco_skill: string;
  declared_skill: string;
}

export interface SkillGroup {
  total: number;
  matched: SkillMatch[];
  not_declared: string[];
  coverage_percent: number | null;
}

export interface SkillGapResponse {
  occupation_uri: string;
  occupation_title: string;
  source: string;
  matching_method: "normalized_exact_v1" | "normalized_exact_bilingual_v2";
  declared_skills: string[];
  unmatched_declared_skills: string[];
  essential: SkillGroup;
  optional: SkillGroup;
}
