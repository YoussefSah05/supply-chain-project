import React from "react";
import { Link } from "react-router-dom";

export default function AccessDenied() {
  return (
    <div className="card accessCard">
      <div className="cardTitle">Access restricted</div>
      <div className="notice">
        This area contains sensitive data. Please contact an administrator if you need access.
      </div>
      <Link className="button secondary" to="/">
        Return to dashboard
      </Link>
    </div>
  );
}
