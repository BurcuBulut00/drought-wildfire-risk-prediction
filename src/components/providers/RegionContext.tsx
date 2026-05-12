import * as React from "react";
import { ILLER, HAVZALAR, AYLAR, MODEL_HEDEFLERI, YILLAR } from "@/lib/mockData";

type Il = (typeof ILLER)[number];
type Havza = (typeof HAVZALAR)[number];
type Ay = (typeof AYLAR)[number];
type Yil = (typeof YILLAR)[number];
type ModelHedefi = (typeof MODEL_HEDEFLERI)[number];

interface RegionState {
  il: Il;
  havza: Havza;
  yil: Yil;
  ay: Ay;
  modelHedefi: ModelHedefi;
  sicaklikAnomalisi: number;
  yagisDegisimi: number;
  kurakStresi: number;
  setIl: (v: Il) => void;
  setHavza: (v: Havza) => void;
  setYil: (v: Yil) => void;
  setAy: (v: Ay) => void;
  setModelHedefi: (v: ModelHedefi) => void;
  setSicaklikAnomalisi: (v: number) => void;
  setYagisDegisimi: (v: number) => void;
  setKurakStresi: (v: number) => void;
}

const RegionContext = React.createContext<RegionState | null>(null);

export function RegionProvider({ children }: { children: React.ReactNode }) {
  const [il, setIl] = React.useState<Il>("Antalya");
  const [havza, setHavza] = React.useState<Havza>("Antalya Havzası");
  const [yil, setYil] = React.useState<Yil>(2024);
  const [ay, setAy] = React.useState<Ay>("Temmuz");
  const [modelHedefi, setModelHedefi] = React.useState<ModelHedefi>("Fire_Occurrence_1_0");
  const [sicaklikAnomalisi, setSicaklikAnomalisi] = React.useState(0);
  const [yagisDegisimi, setYagisDegisimi] = React.useState(0);
  const [kurakStresi, setKurakStresi] = React.useState(0.5);

  const value: RegionState = {
    il,
    havza,
    yil,
    ay,
    modelHedefi,
    sicaklikAnomalisi,
    yagisDegisimi,
    kurakStresi,
    setIl,
    setHavza,
    setYil,
    setAy,
    setModelHedefi,
    setSicaklikAnomalisi,
    setYagisDegisimi,
    setKurakStresi,
  };

  return <RegionContext.Provider value={value}>{children}</RegionContext.Provider>;
}

export function useRegion() {
  const ctx = React.useContext(RegionContext);
  if (!ctx) throw new Error("useRegion must be used within RegionProvider");
  return ctx;
}
