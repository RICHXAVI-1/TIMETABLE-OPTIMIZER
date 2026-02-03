document.addEventListener('DOMContentLoaded', function() {
    // Fetch timetable data from API
    fetch('/api/timetable')
        .then(response => response.json())
        .then(data => {
            renderTimetable(data);
        })
        .catch(error => {
            console.error('Error fetching timetable data:', error);
        });
});

function renderTimetable(data) {
    const timetableContainer = document.getElementById('timetable-container');
    if (!timetableContainer) return;
    
    const entries = data.entries;
    const days = data.days;
    const startTime = data.start_time;
    const endTime = data.end_time;
    
    // Exit if no entries
    if (entries.length === 0) return;
    
    // Generate time slots (hourly from startTime to endTime)
    const timeSlots = generateTimeSlots(startTime, endTime);
    
    // Create the timetable header
    let tableHTML = `
        <table class="table table-bordered">
            <thead>
                <tr>
                    <th style="width: 80px;">Time</th>
                    ${days.map(day => `<th>${day}</th>`).join('')}
                </tr>
            </thead>
            <tbody>
    `;
    
    // Create rows for each time slot
    timeSlots.forEach(slot => {
        tableHTML += `
            <tr>
                <td class="text-center align-middle time-slot">
                    ${formatTimeForDisplay(slot)}
                </td>
                ${days.map(day => {
                    return `<td id="cell-${day}-${slot.replace(':', '')}" class="position-relative" style="min-height: 60px;"></td>`;
                }).join('')}
            </tr>
        `;
    });
    
    tableHTML += `
            </tbody>
        </table>
    `;
    
    // Add table to the container
    timetableContainer.innerHTML = tableHTML;
    
    // Populate the cells with course information
    entries.forEach(entry => {
        const startTimeStr = entry.start_time;
        const endTimeStr = entry.end_time;
        const day = entry.day_of_week;
        
        // Calculate the position and height based on start and end times
        const startSlot = timeSlots.findIndex(slot => slot === startTimeStr);
        const endSlot = timeSlots.findIndex(slot => {
            // Find the last time slot that the entry extends into
            const slotTime = parseTimeString(slot);
            const entryEndTime = parseTimeString(endTimeStr);
            return slotTime >= entryEndTime;
        });
        
        // Calculate height based on duration (in number of slots)
        const durationSlots = endSlot > startSlot ? endSlot - startSlot : 1;
        
        // Create a course block
        const courseBlockHTML = `
            <div class="class-block position-absolute w-100 h-100 top-0 start-0" 
                style="background-color: ${stringToColor(entry.course_code)}; z-index: 10; overflow: hidden;">
                <div class="p-1">
                    <div class="fw-bold">${entry.course_code}</div>
                    <div class="small text-truncate">${entry.course_title}</div>
                    <div class="small">${entry.hall_name}</div>
                    <div class="small">
                        ${entry.start_time} - ${entry.end_time}
                        ${entry.session_number > 1 ? `(Session ${entry.session_number})` : ''}
                    </div>
                    <div class="small text-truncate">
                        ${entry.lecturers.join(', ')}
                    </div>
                </div>
            </div>
        `;
        
        // Find the cell to place this course
        const cell = document.getElementById(`cell-${day}-${startTimeStr.replace(':', '')}`);
        if (cell) {
            cell.innerHTML = courseBlockHTML;
            
            // If course spans multiple time slots, set rowspan
            if (durationSlots > 1) {
                cell.setAttribute('rowspan', durationSlots);
                
                // Hide the cells that are spanned
                for (let i = 1; i < durationSlots; i++) {
                    const nextSlotTime = timeSlots[startSlot + i];
                    if (nextSlotTime) {
                        const nextCell = document.getElementById(`cell-${day}-${nextSlotTime.replace(':', '')}`);
                        if (nextCell) {
                            nextCell.style.display = 'none';
                        }
                    }
                }
            }
        }
    });
}

function generateTimeSlots(startTime, endTime) {
    const timeSlots = [];
    const start = parseTimeString(startTime);
    const end = parseTimeString(endTime);
    
    let current = new Date(start);
    while (current <= end) {
        const hours = current.getHours().toString().padStart(2, '0');
        const minutes = current.getMinutes().toString().padStart(2, '0');
        timeSlots.push(`${hours}:${minutes}`);
        
        // Add one hour
        current.setHours(current.getHours() + 1);
    }
    
    return timeSlots;
}

function formatTimeForDisplay(timeStr) {
    const [hours, minutes] = timeStr.split(':');
    const hour = parseInt(hours, 10);
    const ampm = hour >= 12 ? 'PM' : 'AM';
    const hour12 = hour % 12 || 12;
    return `${hour12}:${minutes} ${ampm}`;
}

function parseTimeString(timeStr) {
    const [hours, minutes] = timeStr.split(':');
    const date = new Date();
    date.setHours(parseInt(hours, 10));
    date.setMinutes(parseInt(minutes, 10));
    date.setSeconds(0);
    date.setMilliseconds(0);
    return date;
}

function stringToColor(str) {
    let hash = 0;
    for (let i = 0; i < str.length; i++) {
        hash = str.charCodeAt(i) + ((hash << 5) - hash);
    }
    
    const colors = [
        'rgba(66, 133, 244, 0.85)',  // Blue
        'rgba(234, 67, 53, 0.85)',   // Red
        'rgba(251, 188, 5, 0.85)',   // Yellow
        'rgba(52, 168, 83, 0.85)',   // Green
        'rgba(155, 89, 182, 0.85)',  // Purple
        'rgba(26, 188, 156, 0.85)',  // Turquoise
        'rgba(211, 84, 0, 0.85)',    // Orange
        'rgba(41, 128, 185, 0.85)',  // Dark Blue
        'rgba(22, 160, 133, 0.85)',  // Green Sea
        'rgba(39, 174, 96, 0.85)',   // Dark Green
        'rgba(44, 62, 80, 0.85)',    // Dark Slate
        'rgba(243, 156, 18, 0.85)',  // Orange
        'rgba(142, 68, 173, 0.85)'   // Wisteria
    ];
    
    return colors[Math.abs(hash) % colors.length];
}
