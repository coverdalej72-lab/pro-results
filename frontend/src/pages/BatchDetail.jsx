import { useParams } from "react-router-dom";
import { BatchView } from "../components/BatchView";

export default function BatchDetail() {
  const { id } = useParams();
  return <BatchView key={id} id={id} />;
}
