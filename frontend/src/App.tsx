import { useAuth0 } from "@auth0/auth0-react";
import { useEffect } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import apiService from "./api";
import Navigation from "./components/Navigation";
import Spinner from "./components/Spinner";
import ActiveSearches from "./pages/ActiveSearches";
import BestAppointments from "./pages/BestAppointments";
import Login from "./pages/Login";
import Patients from "./pages/Patients";
import Search from "./pages/Search";

export default function App() {
    const { isLoading, isAuthenticated, getAccessTokenSilently } = useAuth0();

    useEffect(() => {
        apiService.setCredentialsGetter(async () => ({ accessToken: await getAccessTokenSilently() }));
    }, [getAccessTokenSilently]);

    if (isLoading) {
        return (
            <div className="center-screen">
                <Spinner large />
            </div>
        );
    }

    if (!isAuthenticated) {
        return <Login />;
    }

    return (
        <div className="app">
            <Navigation />
            <main className="app-content">
                <Routes>
                    <Route path="/" element={<ActiveSearches />} />
                    <Route path="/search" element={<Search />} />
                    <Route path="/best-appointments" element={<BestAppointments />} />
                    <Route path="/patients" element={<Patients />} />
                    <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
            </main>
        </div>
    );
}
