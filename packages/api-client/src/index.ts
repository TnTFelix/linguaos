export interface ApiErrorEnvelope {
  code: string;
  message: string;
  request_id: string;
}

export type ProfileType = "kid" | "teen" | "adult";
export type LearningGoal = "general" | "ielts";
