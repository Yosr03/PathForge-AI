export interface StudentProfile {
  name: string;
  field: string;
  skills: string;
  projects: string;
  goals: string;
}

export const DEFAULT_PROFILE: StudentProfile = {
  name: "Nour",
  field: "Big Data & AI",
  skills: "Python, SQL, Machine Learning",
  projects: "",
  goals: "",
};