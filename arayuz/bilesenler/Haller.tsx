import type { ReactNode } from "react";

export function Yukleniyor({ ne }: { ne: string }) {
  return <p className="hal" role="status"><span className="donen" aria-hidden="true" />{ne} yükleniyor…</p>;
}
export function Hata({ baslik, children, yenile }: { baslik: string; children: ReactNode; yenile?: () => void }) {
  return (
    <div className="hal hal-hata" role="alert">
      <h2>{baslik}</h2>
      <p>{children}</p>
      {yenile && <button type="button" className="dugme" onClick={yenile}>Yeniden yükle</button>}
    </div>
  );
}
