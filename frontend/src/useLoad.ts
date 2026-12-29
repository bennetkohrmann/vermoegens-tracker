import { useCallback, useEffect, useState } from 'react'

/** Lädt Daten, liefert {data, error, reload}. */
export function useLoad<T>(load: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(load, deps)
  const reload = useCallback(() => {
    run().then((d) => { setData(d); setError(null) }, (e: Error) => setError(e.message))
  }, [run])
  useEffect(reload, [reload])
  return { data, error, reload }
}
