import { useEffect, useState } from "react";

// Load data, and load it again when one of the inputs changes. A late answer to an old request is ignored.
export function useData(load, inputs) {
  const [state, setState] = useState({ data: null, error: "" });
  useEffect(() => {
    let current = true;
    load()
      .then((data) => current && setState({ data, error: "" }))
      .catch((problem) => current && setState({ data: null, error: problem.message }));
    return () => {
      current = false;
    };
  }, inputs);
  return state;
}
