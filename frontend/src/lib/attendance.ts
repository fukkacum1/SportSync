export type TrainingSessionItem = {
  id: number;
  group_id: number;
  group_name: string | null;
  hall_id: number | null;
  hall_name: string | null;
  conducted_by_staff_membership_id: number | null;
  coach_full_name: string | null;
  session_date: string;
  start_time: string;
  end_time: string;
  activity_name: string;
  notes: string | null;
  status: string;
  status_label: string;
  is_active: boolean;
  attendance_records_count: number;
  created_at: string;
  updated_at: string;
};

export type AttendanceRecordItem = {
  id: number;
  training_session_id: number;
  session_date: string | null;
  activity_name: string | null;
  athlete_id: number;
  athlete_full_name: string | null;
  marked_by_staff_membership_id: number | null;
  marked_by_staff_full_name: string | null;
  status: string;
  notes: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};
