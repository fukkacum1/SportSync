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

export type BranchCreatePayload = {
  club_id: number;
  name: string;
  address: string;
  working_hours?: string | null;
  contact_phone?: string | null;
};

export type HallItem = {
  id: number;
  branch_id: number;
  branch_name: string | null;
  club_id: number | null;
  club_name: string | null;
  name: string;
  capacity: number | null;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type HallCreatePayload = {
  branch_id: number;
  name: string;
  capacity?: number | null;
  description?: string | null;
};
