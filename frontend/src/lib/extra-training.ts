export type ExtraTrainingFormatValue = "individual" | "group";

export type ExtraTrainingSlotItem = {
  id: number;
  coach_staff_membership_id: number;
  coach_full_name: string | null;
  hall_id: number;
  hall_name: string | null;
  branch_id: number | null;
  branch_name: string | null;
  start_at: string;
  end_at: string;
  format: string;
  capacity: number;
  activity_name: string;
  description: string | null;
  price_amount: string | null;
  currency: string;
  status: string;
  is_active: boolean;
  booked_places: number;
  available_places: number;
  is_bookable: boolean;
  created_at: string;
  updated_at: string;
};

export type ExtraTrainingSlotCreatePayload = {
  coach_staff_membership_id: number;
  hall_id: number;
  start_at: string;
  end_at: string;
  format: ExtraTrainingFormatValue;
  capacity: number;
  activity_name: string;
  description?: string | null;
  price_amount?: string | null;
  currency: string;
};

export type ExtraTrainingBookingItem = {
  id: number;
  extra_training_slot_id: number;
  athlete_id: number;
  athlete_full_name: string | null;
  booked_by_parent_id: number | null;
  booked_by_parent_full_name: string | null;
  booked_by_staff_membership_id: number | null;
  booked_by_staff_full_name: string | null;
  status: string;
  slot_start_at: string | null;
  slot_end_at: string | null;
  slot_activity_name: string | null;
  booked_at: string;
  canceled_at: string | null;
  cancellation_reason: string | null;
  notes: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type ExtraTrainingBookingCreatePayload = {
  extra_training_slot_id: number;
  athlete_id: number;
  booked_by_staff_membership_id: number;
  notes?: string | null;
};

export type ExtraTrainingBookingStatusValue =
  | "booked"
  | "canceled"
  | "attended"
  | "no_show";

export type ExtraTrainingBookingCancelPayload = {
  cancellation_reason?: string | null;
};

export type ExtraTrainingBookingStatusUpdatePayload = {
  status: ExtraTrainingBookingStatusValue;
};
