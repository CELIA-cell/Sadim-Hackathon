import { useCallback, useEffect, useRef, useState } from "react";

export default function useFetch(fetcher, fallback) {
  const fallbackRef = useRef(fallback);
  const [data, setData] = useState(fallback);
  const [loading, setLoading] = useState(true);
  const [offline, setOffline] = useState(false);

  const reload = useCallback(() => {
    setLoading(true);
    return fetcher()
      .then((d) => { setData(d); setOffline(false); })
      .catch(() => { setData(fallbackRef.current); setOffline(true); })
      .finally(() => setLoading(false));
  }, [fetcher]);

  useEffect(() => { reload(); }, [reload]);

  return { data, loading, offline, reload };
}