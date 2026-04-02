export type BranchItem = {
  id: number;
  club_id: number;
  club_name: string | null;
  name: string;
  address: string;
  working_hours: string | null;
  contact_phone: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type DirectionItem = {
  id: number;
  branch_id: number;
  branch_name: string | null;
  club_id: number | null;
  club_name: string | null;
  name: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type DirectionCreatePayload = {
  branch_id: number;
  name: string;
  description?: string | null;
};

export type GroupItem = {
  id: number;
  direction_id: number;
  direction_name: string | null;
  branch_id: number | null;
  branch_name: string | null;
  club_id: number | null;
  club_name: string | null;
  name: string;
  min_age: number;
  max_age: number;
  capacity: number;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type GroupCreatePayload = {
  direction_id: number;
  name: string;
  min_age: number;
  max_age: number;
  capacity: number;
  description?: string | null;
};

export type AthleteItem = {
  id: number;
  club_id: number;
  club_name: string | null;
  full_name: string;
  birth_date: string;
  notes: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type AthleteCreatePayload = {
  club_id: number;
  full_name: string;
  birth_date: string;
  notes?: string | null;
};

export type AthleteGroupAssignmentItem = {
  id: number;
  athlete_id: number;
  athlete_full_name: string | null;
  group_id: number;
  group_name: string | null;
  start_date: string;
  end_date: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type AthleteGroupAssignmentCreatePayload = {
  athlete_id: number;
  group_id: number;
  start_date: string;
};


export type AthleteDocumentTypeValue =
  | "birth_certificate"
  | "oms_policy"
  | "sports_insurance"
  | "medical_certificate"
  | "other";

export type AthleteDocumentStatusValue =
  | "valid"
  | "expired"
  | "expiring_soon"
  | "no_expiry";

export type AthleteDocumentItem = {
  id: number;
  athlete_id: number;
  athlete_full_name: string | null;
  uploaded_by_staff_membership_id: number | null;
  uploaded_by_staff_full_name: string | null;
  document_type: AthleteDocumentTypeValue;
  original_filename: string;
  storage_key: string;
  mime_type: string | null;
  document_number: string | null;
  issue_date: string | null;
  expires_at: string | null;
  notes: string | null;
  is_current: boolean;
  is_active: boolean;
  document_status: AthleteDocumentStatusValue;
  expires_in_days: number | null;
  created_at: string;
  updated_at: string;
};

export type AthleteDocumentCreatePayload = {
  athlete_id: number;
  uploaded_by_staff_membership_id?: number | null;
  document_type: AthleteDocumentTypeValue;
  original_filename: string;
  storage_key: string;
  mime_type?: string | null;
  document_number?: string | null;
  issue_date?: string | null;
  expires_at?: string | null;
  notes?: string | null;
  is_current?: boolean;
};
