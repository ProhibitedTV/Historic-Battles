// Coherent illustrative wind, not reconstructed historical measurements.
// Velocity and displacement are analytic derivatives/integrals of the same
// gust envelope. Rain uses displacement and velocity; foliage uses velocity.
float historical_gust_envelope(float t) {
    return 1.0+.32*sin(.84*t)+.14*sin(2.7*t+.5);
}
vec2 historical_wind_velocity(float t) {
    return vec2(2.2,.8)*historical_gust_envelope(t);
}
vec2 historical_wind_displacement(float t) {
    float travel=t+.32*(1.0-cos(.84*t))/.84+.14*(cos(.5)-cos(2.7*t+.5))/2.7;
    return vec2(2.2,.8)*travel;
}
