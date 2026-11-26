import { useRef, useState } from "react";
import { FileUp } from "lucide-react";
import { api, RESULT_ENGINES, NAMES, type ImportedDataset } from "./types";
import { useLanguage } from "./i18n";

const fields = {
  number: "잔기 번호 또는 표기",
  value: "점수 열",
  chain: "체인",
  icode: "삽입 코드",
  wt: "야생형",
  engine: "도구 열",
  unit: "단위 열",
};
type Field = keyof typeof fields;
type Columns = Partial<Record<Field, string>>;
type Preview = {
  headers: string[];
  columns: Columns;
  sample: string[][];
  engine?: string;
  unit?: string;
};
type Source = { name: string; content: string; preview: Preview };

export default function ScoreImport({
  analysisId,
  onImport,
}: {
  analysisId: string;
  onImport: (dataset: ImportedDataset) => void;
}) {
  const { t, message } = useLanguage();
  const [source, setSource] = useState<Source | null>(null);
  const [columns, setColumns] = useState<Columns>({});
  const [engine, setEngine] = useState("");
  const [custom, setCustom] = useState("");
  const [direction, setDirection] = useState("auto");
  const [unit, setUnit] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const picker = useRef<HTMLInputElement>(null);
  const path = `/analyses/${analysisId}/imports`;
  const tool = engine === "custom" ? custom.trim() : engine;
  const unitHint: Record<string, string> = {
    flex_ddg: "REU",
    mcsm_ppi2: "kcal/mol",
    foldx: "kcal/mol",
    saambe3d: "kcal/mol",
    evoef: "EvoEF score",
  };
  const fallback = unit.trim();
  const ready =
    columns.number &&
    columns.value &&
    (tool || columns.engine) &&
    (fallback || columns.unit);

  async function preview(file: File) {
    setSource(null);
    setColumns({});
    setBusy(true);
    setError("");
    try {
      if (!file.size || file.size > 2_000_000)
        throw Error("비어 있지 않은 2 MB 이하 CSV 파일을 선택하세요.");
      const body = { name: file.name, content: await file.text() };
      const data = await api<Preview>(path + "/preview", "POST", body);
      setSource({ ...body, preview: data });
      setColumns(data.columns);
      if (!engine && !data.columns.engine && data.engine) {
        setEngine(data.engine);
        setUnit(data.unit ?? "");
        setDirection("auto");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function submit() {
    if (!source || !ready) return;
    setBusy(true);
    setError("");
    try {
      const dataset = await api<ImportedDataset>(path, "POST", {
        name: source.name,
        content: source.content,
        columns,
        engine: tool,
        unit: fallback,
        direction,
      });
      onImport(dataset);
      setSource(null);
      setColumns({});
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  function columnPicker(field: Field) {
    return (
      <label key={field}>
        {t(fields[field])}
        <select
          aria-label={t(fields[field])}
          value={columns[field] ?? ""}
          onChange={(event) => {
            const next = { ...columns };
            if (event.target.value) next[field] = event.target.value;
            else delete next[field];
            setColumns(next);
          }}
        >
          <option value="">
            {field === "number" || field === "value"
              ? t("열 선택")
              : t("사용 안 함")}
          </option>
          {source?.preview.headers
            .filter(Boolean)
            .map((h) => <option key={h}>{h}</option>)}
        </select>
      </label>
    );
  }

  return (
    <section className="csv-import">
      <h3>{t("서버 결과 CSV 불러오기")}</h3>
      <fieldset disabled={busy}>
        <div className="csv-controls">
          <label>
            {t("계산 도구")}
            <select
              aria-label={t("계산 도구")}
              value={engine}
              onChange={(event) => {
                const selected = event.target.value;
                setEngine(selected);
                setDirection("auto");
                setUnit(unitHint[selected] ?? "");
              }}
            >
              <option value="">{t("CSV의 도구 열 사용")}</option>
              {RESULT_ENGINES.map((id) => (
                <option key={id} value={id}>
                  {NAMES[id]}
                </option>
              ))}
              <option value="custom">{t("기타 도구")}</option>
            </select>
          </label>
          {engine === "custom" && (
            <label>
              {t("도구 이름")}
              <input
                value={custom}
                maxLength={80}
                onChange={(e) => setCustom(e.target.value)}
              />
            </label>
          )}
          <button
            type="button"
            className="button secondary small"
            onClick={() => picker.current?.click()}
          >
            <FileUp size={15} />
            {t("결과 CSV 선택")}
          </button>
          <input
            ref={picker}
            type="file"
            hidden
            accept=".csv,.tsv,text/csv,text/tab-separated-values"
            onChange={(e) => {
              const file = e.currentTarget.files?.[0];
              e.currentTarget.value = "";
              if (file) void preview(file);
            }}
          />
          <a href={`/api/analyses/${analysisId}/import-template.csv`}>
            {t("현재 분석용 CSV 양식")}
          </a>
        </div>
        {source && (
          <>
            <p>
              <strong>{source.name}</strong> · {t("미리보기")}
            </p>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    {source.preview.headers.map((h) => (
                      <th key={h}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {source.preview.sample.map((row, i) => (
                    <tr key={i}>
                      {row.map((cell, j) => (
                        <td key={j}>{cell}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="csv-controls">
              {columnPicker("number")}
              {columnPicker("value")}
              <label>
                {t("CSV에 단위가 없을 때")}
                <input
                  placeholder={t("점수 단위")}
                  value={unit}
                  maxLength={80}
                  onChange={(e) => setUnit(e.target.value)}
                />
              </label>
            </div>
            <details>
              <summary>{t("체인·야생형·도구 등 추가 열 지정")}</summary>
              <div className="csv-controls">
                {(["chain", "icode", "wt", "engine", "unit"] as Field[]).map(
                  columnPicker,
                )}
              </div>
            </details>
            <p>{t("동일한 파일명은 기존 외부 결과를 교체합니다.")}</p>
            <p>
              {t(
                "분석 대상 밖의 체인은 구조와 잔기가 일치할 때 제외하고, 가져온 후 제외 개수를 표시합니다.",
              )}
            </p>
            <label>
              {t("입력 점수의 부호")}
              <select
                value={direction}
                onChange={(event) => setDirection(event.target.value)}
              >
                <option value="auto">
                  {t("자동 (mCSM-PPI2 원본은 양수 = 결합 강화)")}
                </option>
                <option value="weakening_positive">
                  {t("양수 = 결합 약화 (이미 표준화됨)")}
                </option>
                <option value="strengthening_positive">
                  {t("양수 = 결합 강화")}
                </option>
              </select>
            </label>
            {!tool && (!columns.engine || engine === "custom") && (
              <p>{t("계산 도구를 선택하거나 CSV의 도구 열을 지정하세요.")}</p>
            )}
            <button
              type="button"
              className="button primary small"
              disabled={!ready || (engine === "custom" && !tool)}
              onClick={submit}
            >
              {t("결과에 추가")}
            </button>
          </>
        )}
      </fieldset>
      {error && (
        <p role="alert" className="warning-text">
          {message(error)}
        </p>
      )}
    </section>
  );
}
