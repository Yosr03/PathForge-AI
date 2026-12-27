export interface AuthUser {
  id: string;
  first_name: string;
  last_name: string;
  email: string;
}

export interface RegisterRequest {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface AuthResponse {
  user: AuthUser;
}

export interface LogoutResponse {
  success: boolean;
}
