export type StaffRoleValue = "owner" | "admin" | "coach";

export type StaffInvitationStatusValue =
  | "pending"
  | "accepted"
  | "revoked"
  | "expired";

export type StaffInvitation = {
  id: number;
  club_id: number;
  club_name: string | null;
  email: string;
  role: string;
  invited_by_staff_membership_id: number | null;
  invited_by_full_name: string | null;
  accepted_by_user_id: number | null;
  accepted_by_full_name: string | null;
  token: string;
  invitation_link: string | null;
  status: string;
  expires_at: string;
  accepted_at: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type StaffInvitationCreatePayload = {
  club_id: number;
  email: string;
  role: StaffRoleValue;
};

export type StaffMembershipItem = {
  id: number;
  user_id: number;
  user_full_name: string | null;
  user_email: string | null;
  user_phone: string | null;
  club_id: number;
  club_name: string | null;
  role: string;
  role_label: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type StaffInvitationPublic = {
  id: number;
  club_id: number;
  club_name: string | null;
  email: string;
  role: string;
  status: string;
  expires_at: string;
  is_active: boolean;
  is_expired: boolean;
  can_be_accepted: boolean;
};

export type StaffInvitationAcceptResponse = {
  invitation: StaffInvitation;
  membership: {
    id: number;
    club_id: number;
    club_name: string | null;
    role: string;
    is_active: boolean;
  };
  user: {
    id: number;
    email: string;
    full_name: string;
    phone: string | null;
    is_active: boolean;
    created_at: string;
    updated_at: string;
    staff_memberships: Array<{
      id: number;
      club_id: number;
      club_name: string | null;
      role: string;
      is_active: boolean;
    }>;
  };
};
