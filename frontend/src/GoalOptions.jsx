export default function GoalOptions({ catalogue }) {
  return (
    <>
      <optgroup label="Careers">
        {catalogue.careers.map((career) => (
          <option key={career.id} value={career.id}>
            {career.name}
          </option>
        ))}
      </optgroup>
      <optgroup label="Skills">
        {catalogue.skills.map((skill) => (
          <option key={skill.id} value={skill.id}>
            {skill.name}
          </option>
        ))}
      </optgroup>
    </>
  );
}
