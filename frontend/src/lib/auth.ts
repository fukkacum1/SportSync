export type StaffMembership = {
  id: number;
  club_id: number;
  club_name: string | null;
  role: string;
  is_active: boolean;
};

export type AuthUser = {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  staff_memberships: StaffMembership[];
};

export type AuthTokenResponse = {
  access_token: string;
  token_type: string;
  user: AuthUser;
};

export type RegisterPayload = {
  email: string;
  password: string;
  full_name: string;
  phone?: string | null;
};

export type LoginPayload = {
  email: string;
  password: string;
};

export type CreateClubPayload = {
  name: string;
  description?: string | null;
  contact_email?: string | null;
  contact_phone?: string | null;
  timezone?: string;
};

export type CreateClubResponse = {
  club: {
    id: number;
    name: string;
    description: string | null;
    contact_email: string | null;
    contact_phone: string | null;
    timezone: string;
    is_active: boolean;
    created_at: string;
    updated_at: string;
  };
  membership: StaffMembership;
  user: AuthUser;
};
