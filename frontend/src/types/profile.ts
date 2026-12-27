export interface StudentProfile {
  name: string;
  field: string;
  skills: string;
  projects: string;
  goals: string;
}

export const DEFAULT_PROFILE: StudentProfile = {
  name: "",
  field: "",
  skills: "",
  projects: "",
  goals: "",
};
