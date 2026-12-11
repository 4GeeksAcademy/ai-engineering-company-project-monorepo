import type { Note } from "../../../packages/shared/types/talent-tracker";
export type * from "../../../packages/shared/types/talent-tracker";

export interface ListNotesResponse {
  data: Note[];
  meta: { total: number };
}
