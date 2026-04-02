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
