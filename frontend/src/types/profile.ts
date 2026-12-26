export interface StudentProfile {
  name: string;
  firstName: string;
  lastName: string;
  field: string;
  skills: string;
  projects: string;
  goals: string;
}

export const DEFAULT_PROFILE: StudentProfile = {
  name: "",
  firstName: "",
  lastName: "",
  field: "",
  skills: "",
  projects: "",
  goals: "",
};
